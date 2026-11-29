# Yanko ProcessLab · Geometry of Coupled Estimation and Control

Campanha de 29 de novembro de 2026. A pergunta é quanto se pode recuperar por melhorar a decisão com os sensores existentes e quanto exige informação adicional. As referências históricas, o ótimo causal parcial e o oráculo de estado completo têm papéis distintos.

## Começar pelos resultados

| Arquivo | Conteúdo |
|---|---|
| PROTOCOL.md | Protocolo gravado antes de executar o jogo de duas decisões. |
| CONJECTURES.csv | Hipóteses, premissas, prova ou refutação, evidência e decisão de continuidade. |
| CHECKPOINT.md | Linhagem, ambientes, ordem de reprodução, dependências e próximo teste. |
| results/pg_continuous_floor.csv | Piso para qualquer política térmica na fibra de equilíbrio e custos de políticas factíveis com uma análise ou estado completo. |
| results/short_horizon.csv | Verificação do valor de informação em horizonte curto contra a EDO e Riccati, incluindo o caso sem informação. |
| results/delay_grid_check.csv | Tempo de entrega do laudo e retenção de comandos na mesma EDO. |
| results/active_cells.csv | 18 problemas PG/EB com ótimo causal explícito. Linhas dev e validation identificam o papel de cada célula. |
| results/active_branch_costs.csv | Custos dos comandos e separações dos dados antes da decisão terminal. |
| supplements/ | Cadernos de trabalho, matrizes de fontes, scripts de verificação, episódios, tabelas, figuras e pareceres. No Git, os dados volumosos vêm em pacotes de evidência com integridade verificada. |
| models/ | Cópias byte a byte de dois módulos numéricos públicos, com atribuição e licença de origem. |

No PG a incerteza do inventário inicial é uma hipótese física essencial. Para um par equiprovável com composição inicial deslocada em ±0,30 kmol/m³ e referência de equilíbrio, o ótimo térmico de ISE em nove minutos foi 0,00587204 (kmol/m³)²·h. Uma análise inicial simulada com desvio 0,10 kmol/m³ seguida de uma ação admissível atingiu 0,00453741. Com penalidade quadrática positiva de esforço e atuação contínua, a demonstração compara os ótimos e dá um termo dominante proporcional à variância explicada vezes a quinta potência do horizonte. Uma ação única constante tem outro coeficiente.

No EB, os experimentos revelam indistinguibilidade aproximada em condições específicas, inclusive em uma direção que preserva os inventários. O confronto independente entre quatro finalistas usou 192 episódios e oito sementes novas. O candidato de 26/11 reduziu simultaneamente IAE e RMSE em 30/32 casos regulatórios contra PI informado e em 0/32 contra NMPC40. A tabela de custos computacionais e os resultados de estresse acompanham os episódios.

## Reproduzir o núcleo

Requer Python 3.12 com as dependências de requirements.txt. Execute no diretório deste README. As saídas numéricas ficam em results e os gráficos em figures. Use diretório de trabalho copiado para comparar saídas com os arquivos congelados.

~~~bash
OPENBLAS_NUM_THREADS=1 python experiments/reactor_game.py
OPENBLAS_NUM_THREADS=1 python experiments/pg_thermal_floor.py
OPENBLAS_NUM_THREADS=1 python experiments/pg_short_horizon.py
OPENBLAS_NUM_THREADS=1 python experiments/time_structure.py
OPENBLAS_NUM_THREADS=1 python experiments/campaign_figures.py
~~~

No checkout Git, o comando a seguir instala os dados suplementares ao lado das fontes e verifica cada SHA-256. No pacote integral entregue ao pesquisador esses diretórios já estão expandidos.

~~~bash
python unpack_evidence.py
~~~

O registro de conjecturas aponta tanto para dados públicos quanto para demonstrações completas do checkpoint particular. As cópias de manuscrito em português ou inglês ficam na entrega ao pesquisador; o histórico público conserva o protocolo, código, evidências, resultados de auditoria e trilha bibliográfica.

Os artigos de referência, os arquivos proprietários MATLAB/Simulink/Aspen e as planilhas particulares de origem não fazem parte do conjunto público. Os módulos de novos experimentos usam os modelos identificados abaixo. Para a reexecução literal dos episódios arquivados, o pesquisador deve ter as versões pessoais identificadas por hash. A ponte histórica fornece seus novos dados e os hashes dos pacotes de entrada.

## Fontes numéricas imutáveis

- PG SI fiel ao bloco MATLAB: commit 165690cb13a5c4f903193bc2e8e5b1967594d916, caminho research/pg_information_control_frontier/src/model.py. SHA-256 0bd4c320d2ef6d164b6348a1e7f5ccaafe55ee4bfefda53c136d75053add9aae.
- EB, reator 1 da reconstrução: commit 17979e2e047fd743c510cda65d258df6c900b6d0, caminho research/ethylbenzene/model.py. SHA-256 6126af707269a656430108c008d4fc619c09b81d53ad914200da192afa5e326f.
- MATLAB original modeloCT.m: commit PG acima, caminho research/darwin-observer/vendor/thesis_original/modeloCT.m, SHA-256 d7b785681794850a4b78c2b8cfab2151f71b35b4d389efbf77383ecd8c10d086.
- A variante TypeScript pública de PG SI converge a 340,303489 K na configuração de novembro. O port do bloco MATLAB usado no núcleo acima dá 332,333618 K no ponto nominal. A proveniência distinta é parte do experimento.

A produção desta sessão é uma campanha computacional. O ótimo analítico de um jogo finito, a prova física em uma classe contínua restrita, o desempenho de um solver e os dados de instalação industrial exigem evidências diferentes.
