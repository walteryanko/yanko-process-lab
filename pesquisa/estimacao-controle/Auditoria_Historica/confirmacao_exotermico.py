"""Confirmação com sementes novas para o par da seleção com teto.
Uso: python confirmacao_exotermico.py /caminho/Yanko_Pesquisa_Quatro_Reatores.zip
"""
import csv
import io
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

OUT = Path(__file__).resolve().parent
BASE = ('LKF-load', 'PI-source')
ESCOLHIDO = ('EKF-heat', 'INV-6')
SEEDS = tuple(range(81001, 81017))


def dump(filename, rows):
    with (OUT / filename).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def simular(pacote):
    prefix = 'Yanko_Quatro_Reatores/exotermico/'
    with ZipFile(pacote) as z, TemporaryDirectory() as td:
        path = Path(td) / 'campaign.py'
        path.write_bytes(z.read(prefix + 'campaign.py'))
        spec = spec_from_file_location('processlab_exotermico', path)
        m = module_from_spec(spec)
        spec.loader.exec_module(m)
        for n in z.namelist():
            if n.startswith(prefix) and n.endswith('.csv'):
                for record in csv.DictReader(io.StringIO(z.read(n).decode())):
                    assert record.get('seed') not in set(map(str, SEEDS))
        rows = []
        for seed in SEEDS:
            for sc in [*m.SCEN, 'stress']:
                a = m.episode(*BASE, sc, seed)
                b = m.episode(*ESCOLHIDO, sc, seed)
                row = {'semente': seed, 'cenario': sc}
                for i, title in enumerate(['rmse', 'iae', 'tv', 'fracao_sat', 'min_T_acima_400', 'T_max']):
                    row[title + '_base'] = a[i]
                    row[title + '_par'] = b[i]
                rows.append(row)
        dump('confirmacao_exotermico_episodios.csv', rows)
    return rows


def resumir(rows):
    sums = []
    for label, keep in [('primario', lambda s: s != 'stress'),
                        ('stress', lambda s: s == 'stress'),
                        *((c, lambda s, c=c: s == c) for c in ['servo', 'feedT', 'feedC', 'combined'])]:
        subset = [r for r in rows if keep(r['cenario'])]
        record = {'conjunto': label, 'episodios': len(subset),
                  'ganhou_nas_3': sum(all(r[k+'_par'] < r[k+'_base'] for k in ('rmse','iae','tv')) for r in subset),
                  'T_max_base': max(r['T_max_base'] for r in subset), 'T_max_par': max(r['T_max_par'] for r in subset)}
        rng = np.random.default_rng(90128)
        indices = rng.choice(len(SEEDS), size=(10000,len(SEEDS)), replace=True)
        for k in ['rmse','iae','tv']:
            a, b = [np.array([mean(r[k+'_'+p] for r in subset if r['semente']==s) for s in SEEDS]) for p in ['base','par']]
            reduction = 100*(1-b.mean()/a.mean())
            boot = 100*(1-b[indices].mean(axis=1)/a[indices].mean(axis=1))
            lo, hi = np.quantile(boot, [.025,.975])
            record.update({k+'_base':a.mean(), k+'_par':b.mean(), k+'_reducao_pct':reduction,
                           k+'_ICinf':lo, k+'_ICsup':hi})
        sums.append(record)
    dump('confirmacao_exotermico_resumo.csv', sums)


if __name__ == '__main__':
    resumir(simular(sys.argv[1]))
