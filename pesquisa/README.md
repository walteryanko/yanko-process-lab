# Pesquisas em estimação, controle e decisão

Nos simuladores, o operador nem sempre mede a variável que precisa controlar. Estes experimentos separam três perguntas: o que um sensor permite inferir, como a incerteza altera uma decisão e em que cenários um controlador perde desempenho.

| Coleção | Por onde começar |
| --- | --- |
| Quatro reatores | [Auditoria e limites](quatro-reatores/validacao/LEIA_AUDITORIA.md) · [resultados por cenário](quatro-reatores/validacao/per_scenario.csv) |
| Estimação e controle | [Índice das campanhas](estimacao-controle/LEIA-ME.md) · [resultados de etilbenzeno](estimacao-controle/EB_R1/final_summary.csv) |
| GCE | [Hipóteses e seu estado](gce/CONJECTURES.csv) · [protocolo](gce/PROTOCOL.md) · [implementação gaussiana](gce/experiments/gaussian_menu.py) |

O teste ordinário compara quatro reatores. O teste de estresse disponível cobre três. Médias entre cenários não garantem melhora em cada episódio. Os resultados vêm de simulações; não são medições nem validação em planta.

Para conferir as razões entre as médias publicadas e a previsão analítica do caso gaussiano, instale NumPy e SciPy e execute `python verificar.py` nesta pasta. Para investigar uma campanha, use as rotinas, tabelas e instruções da respectiva pasta. Os textos originais podem mencionar PDFs, figuras, pesos ou anexos não redistribuídos nesta edição; parte das reproduções completas exige esses materiais. Aqui estão os códigos e tabelas, as referências declaradas e as licenças originais correspondentes. O repositório não licencia artigos nem ilustrações de terceiros.

## Versões de pesquisa no GitHub

Cada link abre a pasta de pesquisa no ramo correspondente. O ZIP inclui o estado daquele ramo inteiro.

| Linha de investigação | Download |
| --- | --- |
| [Operação além do regime convencional](https://github.com/walteryanko/yanko-process-lab/tree/research/beyond-conventional-operation-20261010/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/beyond-conventional-operation-20261010.zip) |
| [Observador Darwin](https://github.com/walteryanko/yanko-process-lab/tree/research/darwin-observer-v1-20261017/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/darwin-observer-v1-20261017.zip) |
| [Darwin no modelo reduzido de PG](https://github.com/walteryanko/yanko-process-lab/tree/research/darwin-pg-reduced-20261020/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/darwin-pg-reduced-20261020.zip) |
| [Darwin e os observadores da dissertação](https://github.com/walteryanko/yanko-process-lab/tree/research/darwin-thesis-comparison-20261018/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/darwin-thesis-comparison-20261018.zip) |
| [Combinações para etilbenzeno](https://github.com/walteryanko/yanko-process-lab/tree/research/ethylbenzene-combinations/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/ethylbenzene-combinations.zip) |
| [Schrödinger-KF no etilbenzeno](https://github.com/walteryanko/yanko-process-lab/tree/research/ethylbenzene-schrodinger-kf-20261022/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/ethylbenzene-schrodinger-kf-20261022.zip) |
| [GCE: limites da informação](https://github.com/walteryanko/yanko-process-lab/tree/research/gce-information-limits-20261129/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/gce-information-limits-20261129.zip) |
| [Equilíbrio calibrado (NAKE)](https://github.com/walteryanko/yanko-process-lab/tree/research/nake-calibrated-equilibrium/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/nake-calibrated-equilibrium.zip) |
| [PG: comparação de estimadores](https://github.com/walteryanko/yanko-process-lab/tree/research/pg-estimator-benchmark-20261020/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/pg-estimator-benchmark-20261020.zip) |
| [PG: fronteira entre informação e controle](https://github.com/walteryanko/yanko-process-lab/tree/research/pg-information-control-frontier-20261020/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/pg-information-control-frontier-20261020.zip) |
| [Premonition MPC](https://github.com/walteryanko/yanko-process-lab/tree/research/premonition-mpc-v1-20261018/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/premonition-mpc-v1-20261018.zip) |
| [RSI no ProcessLab](https://github.com/walteryanko/yanko-process-lab/tree/research/rsi-processlab-20261011/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/rsi-processlab-20261011.zip) |
| [Schrödinger-KF](https://github.com/walteryanko/yanko-process-lab/tree/research/schrodinger-kf-v1-20261017/research) | [ZIP da versão](https://github.com/walteryanko/yanko-process-lab/archive/refs/heads/research/schrodinger-kf-v1-20261017.zip) |

Para contribuir, siga o [guia](../CONTRIBUTING.md). Em uma comparação numérica, registre a versão, a semente, o conjunto de cenários e o resultado de referência.
