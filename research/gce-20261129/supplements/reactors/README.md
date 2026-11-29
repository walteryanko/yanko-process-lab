# Geometry of Coupled Estimation and Control · reatores

O relatório `REATORES.md` descreve as equações, os resultados e os limites físicos e estatísticos. O suplemento `MALHA_E_SINAL.md` demonstra como a discretização da ação modifica a interpretação de um sensor fraco. A simulação é reproduzível localmente, com Python 3.12 e um compilador C para a auditoria do EB.

```bash
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python reactor_pairs.py
python observers.py > results/observer_run.json
python verification.py
python summarize.py
python mesh_limit.py > results/mesh_run.json
python inventory_appendix/inventory.py
```

## Proveniência

| Entrada imutável | Revisão ou acervo | SHA-256 dos bytes usados |
|---|---|---|
| `inputs/pg_source.py` | `research/darwin-observer/vendor/legacy_model.py`, commit `165690cb13a5c4f903193bc2e8e5b1967594d916` em walteryanko/yanko-process-lab | `0bd4c320d2ef6d164b6348a1e7f5ccaafe55ee4bfefda53c136d75053add9aae` |
| `inputs/eb_source.py` | `research/ethylbenzene/model.py`, commit `17979e2e047fd743c510cda65d258df6c900b6d0`, idêntico a `EB_R1/model.py` de 26/11 | `6126af707269a656430108c008d4fc619c09b81d53ad914200da192afa5e326f` |
| `inputs/eb_nov26.c` | `EB_R1/kernel.c`, material primário `ProcessLab_Codigo_e_Resultados.zip`, SHA-256 do ZIP `9526df465282c1634e65a59a982f05e43abf9ca4f7c71463a6c1075ae04151b8` | `306a24bc74c2024fe1aa328cdec2297bb8b2ad7d366c9909a6bc5abce9e7f0bb` |
| `protocol.json` | Desenho primário fixado antes de calcular os riscos | `bdd5609ff7fb311a23c7eda9a61d11c1e5a0058ec96cf2510efff28886f81cfb` |

O modelo da dissertação tem o mesmo `modeloCT.m` no original recuperado e no histórico da branch. O código de campanha não altera os modelos congelados. O kernel C é compilado em pasta temporária e serve como avaliador independente das duas leis térmicas. A fonte dos modelos permanece sob a licença em `inputs/LICENSE`. Foram utilizados resultados da auditoria de novembro para identificar a linhagem e testar a implementação. Os novos custos foram recalculados nas ODEs.

## Conteúdo dos resultados

| Arquivo em `results/` | Conteúdo |
|---|---|
| `decisions.csv` | 1.080 riscos ótimos e das regras sem dado/MAP, sobreposição, limites inferiores, métricas físicas por desenho, grade, condições e tela térmica |
| `objective_grid.csv` | 5.292 avaliações físicas por par, lei, cenário, comando e mundo |
| `state_estimation.csv` | RMSE e RMSE normalizado exatos de cada estado e da variável-alvo na decisão |
| `history.csv`, `traces/*.npz` | Médias de sensores por mundo, trajetórias de prefixo e previsões dos 49 comandos no horizonte. O NPZ usa eixos tempo, ação, mundo, estado |
| `action_probabilities.csv` | Distribuições condicionais de comandos com a regra bayesiana, corte de exportação (10^{-10}) |
| `scenario_summary.csv`, `validation_groups.csv` | Frações recuperáveis e frequência de melhorias em todos os casos, incluindo empates |
| `observer_comparison.csv` | EKF, UKF, MHE escalares, MAP, Bayes e ação cega com ruído pareado, RMSE, risco e intervalos |
| `pg_symmetry_checks.csv`, `observer_model_checks.csv` | Checagem do modo invariante e dos custos nos extremos da malha interpolada |
| `verification.csv`, `verification.json` | Radau independente, kernel C e quadratura das densidades gaussianas |
| `assay_process_noise.csv` | Inversão da vantagem sob inovação escalar, fórmulas, condição via covariância e Monte Carlo com 200 mil amostras |
| `mesh_reactors.csv`, `mesh_decision_boundaries.csv`, `mesh_value_checks.csv` | Fronteiras em 13–385 comandos e curva marginal de valor para o mesmo experimento físico |
| `mesh_analytic_example.csv` | Duplo limite de malha e informação da proposição quadrática |
| `runtime.csv`, `run.json`, `observer_run.json`, `sensitivity.json`, `mesh_run.json` | Ambiente, contagens, tempos efetivamente medidos e tolerâncias conferidas |

O anexo `inventory_appendix/` contém 27 configurações químicas adicionais que conservam os inventários de átomos relevantes, M0 para o PG e as duas leis de retirada para o EB. Registra inclusive o cenário de PG cujo prefixo viola a tela térmica.

As figuras estão em PDF vetorial e PNG. A coluna `pair` usa a palavra inglesa `null` para o modo térmico invisível do PG. Em pandas, abra as tabelas com `keep_default_na=False` para conservar esse identificador. O conjunto `infeasible.csv` é vazio porque todas as combinações examinadas tinham pelo menos um comando termicamente admissível.
