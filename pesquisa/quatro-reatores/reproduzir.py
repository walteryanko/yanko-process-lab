"""Executa a campanha ou reconstrói as tabelas e figuras a partir dos dados distribuídos."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
FULL = {
    'exotermico': ['campaign.py development', 'campaign.py refinement', 'campaign.py validation', 'follow_on.py', 'summarize.py', 'figura.py'],
    'serie': ['campanha.py nominal', 'campanha.py develop', 'campanha.py test', 'diagnosticos.py', 'verificar.py'],
    'batelada': ['run.py --stage dev', 'run.py --stage test', 'diagnostics.py', 'secondary.py dev', 'secondary.py test', 'secondary_intervals.py', 'figure.py'],
    'neutralizacao': ['campaign.py', 'stress.py', 'source_closed_loop.py'],
    'auditoria': ['batch_pmp.py'],
    'metodo': ['batelada_grade_inicial.py'],
}
ANALYSIS = {
    'validacao': ['check_freezes.py', 'audit.py', 'replay_exotermico.py'],
    'metodo': ['busca.py', 'condicao_colunas.py', 'mensagens.py'],
    'sintese': ['figuras.py'],
}

def execute(groups):
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MPLBACKEND='Agg')
    for directory, commands in groups.items():
        for command in commands:
            print(f'{directory} / {command}', flush=True)
            subprocess.run([sys.executable, *command.split()], cwd=ROOT / directory, env=env, check=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('etapa', choices=['analise','completa'], nargs='?', default='analise')
    args = parser.parse_args()
    if args.etapa == 'completa':
        execute(FULL)
    execute(ANALYSIS)
