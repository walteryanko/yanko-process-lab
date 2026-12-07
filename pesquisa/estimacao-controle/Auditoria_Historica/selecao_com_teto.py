"""Releitura da grade INICIAL com teto TV_dev <= 110% da referência.
Uso: python selecao_com_teto.py /caminho/Yanko_Pesquisa_Quatro_Reatores.zip
Apenas para escolher o par são usados os dados de desenvolvimento.
A avaliação da TV da batelada reproduz as rotinas do pacote; requer CasADi, NumPy e SciPy.
"""
import csv
import io
import json
import sys
from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = 'Yanko_Quatro_Reatores/'
TV = dict(exotermico='tv', serie='TV', batelada='TV_K', neutralizacao='actuator_TV')
CAP = 1.10


def read(z, f):
    return list(csv.DictReader(io.StringIO(z.read(ROOT + f).decode())))


def batch_motion(z, table, chosen, base):
    import numpy as np
    with TemporaryDirectory() as temp:
        path = Path(temp) / 'run.py'
        path.write_bytes(z.read(ROOT + 'batelada/run.py'))
        spec = spec_from_file_location('modelo_lote_20261123', path)
        study = module_from_spec(spec)
        spec.loader.exec_module(study)
        nominal = np.array([float(r['T_K']) for r in read(z, 'batelada/nominal_trajectory.csv') if r['T_K']])
        anchors = {(r['scenario'], r['seed']): float(r['B_oracle']) for r in read(z, 'batelada/episodes.csv')
                   if r['phase'] == 'test' and (r['estimator'], r['controller']) == base}
        cfg = dict(prior=.22, period=5, kp=65.)
        states = study.nominal_states(nominal)
        for row in table:
            pair = row['estimator'], row['controller']
            if pair not in [chosen, base]:
                continue
            key = row['scenario'], row['seed']
            m, _ = study.simulate(cfg, *pair, nominal, states,
                                  study.batch(key[0], int(key[1])), anchors[key])
            assert abs(m['rmse'] - float(row['rmse'])) < 1e-9
            assert abs(m['regret'] - float(row['regret'])) < 1e-9
            row['TV_K'] = m['TV_K']


def metricas(z, reactor, cfg, split, finalists=None):
    schema = cfg[split]
    cols = cfg['columns']
    base = tuple(cfg['base'])
    by_pair = defaultdict(list)
    for f in schema['files']:
        table = read(z, f)
        if reactor == 'batelada' and split == 'holdout':
            batch_motion(z, table, finalists, base)
        for row in table:
            pair = row[cols['e']], row[cols['c']]
            if pair[0] not in cfg['estimators'] or pair[1] not in cfg['controllers']:
                continue
            if finalists is not None and pair not in [base, finalists]:
                continue
            if any(row[k] not in allowed for k, allowed in schema['filters'].items()):
                continue
            by_pair[pair].append(tuple(float(row[k]) for k in [cols['rmse'], cols['control'], TV[reactor]]))
    assert len({len(rows) for rows in by_pair.values()}) == 1
    means = {p: [mean(v) for v in zip(*rows)] for p, rows in by_pair.items()}
    return ({p: tuple(a / b for a,b in zip(v, means[base])) for p,v in means.items()},
            len(by_pair[base]))


def main():
    report = []
    with ZipFile(sys.argv[1]) as z:
        cfg = json.loads(z.read(ROOT + 'metodo/grades.json'))
        for reactor, c in cfg.items():
            train, ndev = metricas(z, reactor, c, 'development')
            eligible = [p for p, v in train.items() if v[2] <= CAP]
            def order(p):
                e, ctrl, tv = train[p]
                return (max(e,ctrl), e + ctrl, tv, p)
            winner = min(eligible, key=order)
            test, ntest = metricas(z, reactor, c, 'holdout', winner)
            e, ctrl, tv = test[winner]
            report.append(dict(reator=reactor, teto_dev=CAP, pares_elegiveis=len(eligible),
                               pares_triagem=len(train), episodios_dev=ndev, episodios_teste=ntest,
                               estimador=winner[0], controlador=winner[1], razao_TV_dev=train[winner][2],
                               razao_RMSE_teste=e, razao_erro_controle_teste=ctrl, razao_TV_teste=tv))
    with Path(__file__).with_name('selecao_com_teto.csv').open('w', newline='') as f:
        writer=csv.DictWriter(f, fieldnames=report[0].keys())
        writer.writeheader()
        writer.writerows(report)

if __name__ == '__main__':
    main()
