# Checkpoint científico · 29/11/2026

## Proveniência e retomada

Repositório walteryanko/yanko-process-lab, branch research/gce-information-limits-20261129. O primeiro pai preservado é f4444d4c238291b8633743930249ee387ad94541 em main. O protocolo de duas decisões foi gravado em 388ea9c15d017f75a481bdf9b872fda473f1435f antes de seus ensaios. O checkpoint numérico intermediário é 26726ac114e56eacd0a522a861ddcc1bce68e683. O commit final é identificável pelo HEAD da branch, pelo link imutável da entrega ou pelo arquivo GIT_REVISION.txt do pacote particular.

O protocolo prévio governa somente o núcleo de duas decisões. Os experimentos exploratórios de matemática, desafios adversariais e os desenhos reservados das demais frentes têm seus próprios registros. O desafio de inventários, a análise de curvatura, e a lei de horizonte curto foram desenvolvidos durante a sessão. A ponte entre os controladores históricos teve protocolo e novos seeds próprios.

## Evidência congelada

1. Validar os arquivos com SHA256SUMS no pacote particular. No checkout, executar unpack_evidence.py, que checa os pacotes e cada item.
2. Executar o núcleo conforme README. A igualdade de somas de probabilidades e as relações de dominância são testadas no próprio driver. Dobrar a resolução temporal preservou as escolhas de primeiro comando. O revisor refez independentemente 18 decisões integrando o mínimo das densidades, com desvio máximo de 1,69e−10.
3. Em supplements/benchmarks, seguir README para o POMDP, LQG e ruído de locação. O cálculo exato de Pareto enumerou 279.936 políticas. Os seeds de validação e os dados por episódio estão no suplemento. Em supplements/math, seguir README para o CSTR isotérmico e a MMSE.
4. Em supplements/reactors, seguir README e inventory_appendix/README.md. Há 54 configurações principais e um desafio de 27 configurações de inventários, incluindo caso inviável. Os arquivos brutos e as verificações DOP853, Radau e núcleo C são fornecidos. Os ensaios de EKF/UKF/MHE do suplemento usam uma coordenada incerta binária ou contínua aproximada conforme o método, com o mesmo terminal.
5. Em supplements/historical_audit, seguir REPRODUCAO.md. Foram reexecutados os 2.048 episódios PG e 864 EB da confirmação de 26/11. Os dados individuais de novos confrontos permitem análise sem acesso aos arquivos particulares. A reprodução dos antigos solvers usa os pacotes originais de 22/11 e 26/11, compilador C, openpyxl e as bibliotecas dos pacotes recuperados. O NMPC40 da ponte usa SLSQP. As sementes estão registradas. Os hashes distinguem os materiais recuperados.
6. Em supplements/verification, executar verify_exact.py, verify_smt.py (requer libz3) e verify_short_horizon.py. Os nove lemas algébricos com resposta unsat, o POMDP micro e os 48 casos racionais não formalizam o teorema da EDO. Em supplements/review, a quadratura independente pode ser repetida com verify_referee.py, apontando a results/ da raiz conforme --help.
7. Conferir a bibliografia principal em supplements/literature/matriz_estado_arte.csv, 54 referências. O arquivo registro_buscas.csv documenta os termos e URLs; buscas complementares estão nos cadernos de matemática e no parecer. As 156 consultas da triagem inicial e 727 pares consulta/URL não equivalem a esse número de artigos lidos.

## Limites de reprodução e interpretação

Ferramentas efetivamente utilizadas incluem Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3, SymPy 1.14.0, Matplotlib 3.10.8, CasADi 3.8.2, C, Node e Z3 4.13.3 em Linux. Tempos de CPU pertencem à configuração de cada frente, sem conversão em horas de trabalho. Os documentos foram preparados com Pandoc, LibreOffice, ReportLab e PyMuPDF. Não houve ensaio de planta, compra de APIs ou submissão editorial.

CPU, penalidade de movimento, TV e dever térmico têm definições diferentes. Não há orçamento financeiro calibrado para valor líquido do analisador. Temperaturas e violações documentadas valem para o modelo indicado. A pesquisa não fechou o problema global do EB ou a diferença ótima dos benchmarks longos de novembro. O cenário de estoque incerto em PG é incompatível com a hipótese de inventário inicial conhecido; os dois braços estão distinguidos.

## Próximo ensaio prioritário

Pergunta aberta: persiste uma fração irrecuperável em malha longa quando tanto a energia da reação quanto os estoques obedecem a restrições fisicamente identificadas? Usar primeiro o EB com o PI de retirada de calor recuperado do Aspen e conservações confirmadas. Fixar separadamente aquecimento, refrigerante e capacidade da camisa, obter fechamento de energia e limites de temperatura antes de comparar algoritmos. No PG, usar um ensaio EI com uma única mudança de hipótese por vez: exatidão dos inventários, variação de capacidades térmicas, atraso do laudo e limite de velocidade da válvula.

Congelar custos e restrições do MPC e do oráculo, usar ruído e perturbações comuns e separar orçamento de CPU do de informação. Preservar um grupo de validação com sementes inéditas. Formular uma cota inferior por alcance para as leis de observações sob todas as políticas admissíveis e uma superior por controle implementável. Só atribuir parcelas de ganho quando o intervalo entre cotas for suficientemente estreito em relação ao efeito e às tolerâncias de simulação. Em paralelo, verificar a anterioridade exata do teto de curvatura para menus finitos e da classificação da MMSE binária na literatura de teoria da decisão e informação.
