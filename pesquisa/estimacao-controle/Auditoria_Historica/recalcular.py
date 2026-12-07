"""Auditoria de compromisso com a atuação. Python 3, biblioteca padrão.
python recalcular.py --pacote /caminho/Yanko_Pesquisa_Quatro_Reatores.zip
python recalcular.py  (recalcula a partir do extrato emparelhado)
"""
import argparse
import csv
import io
import json
from math import isclose
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
CAMPANHA = 'Yanko_Quatro_Reatores/'
COLUNAS_TV = {'Exotérmico': 'tv', 'Batelada': 'TV_K',
              'Van de Vusse': 'TV', 'Neutralização': 'actuator_TV'}


def write_csv(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def extrair(pacote):
    pairs = []
    with ZipFile(pacote) as arq:
        cfg = json.loads(arq.read(CAMPANHA + 'validacao/config.json'))
        for case, c in cfg.items():
            columns = {v: k for k, v in c['rename'].items()}
            tab = csv.DictReader(io.StringIO(arq.read(CAMPANHA + c['csv']).decode()))
            by_episode = {}
            for row in tab:
                if row[columns.get('split', 'split')] not in c['splits']:
                    continue
                candidate = '|'.join(row[k] for k in c['candidate_from'])
                if candidate not in [c['baseline'], c['winner']]:
                    continue
                key = (row.get('scenario', 'perfis'), row['seed'])
                role = 'base' if candidate == c['baseline'] else 'par'
                record = by_episode.setdefault(key, {'caso': case, 'familia': key[0], 'semente': key[1]})
                if 'est_' + role in record:
                    raise ValueError('Episódio repetido')
                for metric, column in [('est', columns['est']), ('ctrl', columns['ctrl']), ('tv', COLUNAS_TV[case])]:
                    record[metric + '_' + role] = float(row[column])
            assert all(len(x) == 9 for x in by_episode.values())
            pairs.extend(by_episode.values())
    write_csv('episodios.csv', pairs)


def auditar():
    with (OUT / 'episodios.csv').open() as f:
        data = list(csv.DictReader(f))
    summary = []
    for case in COLUNAS_TV:
        rows = [r for r in data if r['caso'] == case]
        ratios = {m: mean(float(r[m + '_par']) for r in rows) /
                      mean(float(r[m + '_base']) for r in rows)
                  for m in ['est', 'ctrl', 'tv']}
        score = max(ratios['est'], ratios['ctrl'])
        if ratios['tv'] <= 1 or score >= 1:
            raise ValueError('Fórmula do ponto de indiferença requer ganho em F e aumento em TV')
        cutoff = (1 - score) / (ratios['tv'] - 1)
        assert isclose(score + cutoff * ratios['tv'], 1 + cutoff)
        two = [r for r in rows if all(float(r[m + '_par']) < float(r[m + '_base']) for m in ['est', 'ctrl'])]
        constrained_wins = lambda tol: sum(float(r['tv_par']) <= (1 + tol) * float(r['tv_base']) for r in two)
        summary.append({'caso': case, 'episodios': len(rows), 'vitorias_duplas': len(two),
                        'duplas_com_TV_ate_base': constrained_wins(0),
                        'duplas_com_TV_ate_110pct': constrained_wins(0.10),
                        'razao_est': ratios['est'], 'razao_ctrl': ratios['ctrl'], 'razao_tv': ratios['tv'],
                        'peso_de_indiferenca_TV': cutoff})
    assert sum(len([r for r in data if r['caso'] == c]) for c in COLUNAS_TV) == 196
    write_csv('compromisso_com_atuacao.csv', summary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pacote', type=Path)
    args = parser.parse_args()
    if args.pacote:
        extrair(args.pacote)
    auditar()
