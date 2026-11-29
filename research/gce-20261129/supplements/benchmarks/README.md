# Bancos sintéticos de estimação e controle sob informação parcial

Esta frente acrescenta três bancos complementares. O experimento de locação binária tem uma condição global demonstrada para decidir se compensa sondar. O problema causal de horizonte finito permite decompor o desempenho exatamente. O exemplo LQG fornece uma referência cuja solução e geometria já são conhecidas. Os valores abaixo se aplicam aos modelos especificados.

## Critério de sondagem

Para duas hipóteses equiprováveis, a ação inicial paga `aᵀRa` e produz `Y=s(a)+θBa+V`. Uma segunda ação minimiza a perda quadrática em relação ao alvo `ū+θd`. Defina `β=dᵀWd>0` e a matriz de Fisher de locação `I=4∫∇√f∇√fᵀ`. Se `R≻0`, `f>0` quase sempre e `√f∈H¹`, o único ótimo global é deixar a sonda desligada exatamente quando `R⪰βBᵀIB`. Na direção em que a desigualdade falha, sondas arbitrariamente pequenas reduzem a perda total. A prova completa, as hipóteses e os precedentes estão em [THRESHOLD_NOTE_EN.md](THRESHOLD_NOTE_EN.md).

No sistema `x₀=θ, x₁=θ+a, y=x₁²+V, x₂=x₁+b`, o custo é `λa²+x₂²`. O limiar é `λ=4I`. O preço λ=4,5 produz os seguintes resultados com variância unitária em todos os casos.

| Ruído | Limiar λ | Amplitude escolhida | Custo obtido |
|---|---:|---:|---:|
| Gaussiano | 4,0000 | 0 | 1 |
| Logístico | 4,3865 | 0 | 1 |
| Student t com 5 graus de liberdade | 5,0000 | 0,11564 | 0,996745 |
| Mistura gaussiana simétrica | 7,7266 | 0,15442 | 0,967397 |
| Laplace | 8,0000 | 0,16661 | 0,969554 |
| Uniforme | sonda vantajosa para todo λ finito positivo | 0,12830 | 0,925926 |

O caso uniforme tem solução fechada, mas a raiz de sua densidade não pertence a H¹. Para os demais casos, o teorema certifica o lado do limiar. A amplitude finita abaixo do limiar foi calculada numericamente para ruídos regulares não gaussianos. A busca usa 121 nós em um intervalo que contém todo valor melhor que zero e refina todos os mínimos locais detectados. O custo indicado é, nesse caso, o custo de uma sonda realizável. O mapa de sinais nos limiares e em duas direções de atuação foi verificado em um canal vetorial com ruídos normal e logístico independentes.

O modelo gaussiano também permite comparar a sobreposição de Le Cam com a perda de decisão. A razão MMSE/sobreposição cresce de 1 a π/2. Minimizar o custo relaxado com a sobreposição pode prescrever sondar quando o ótimo real é desligar. Por exemplo, no preço normalizado ρ=2, o custo verdadeiro de seguir a escolha relaxada é 1,039675, contra 1 no ótimo.

## Jogo causal com sensor dependente da ação

O estado latente `θ∈{−1,+1}` permanece constante durante um episódio. Antes do passo t, o controlador conhece o prior e o histórico das observações e ações. Escolhe `u∈{−1,0,+1}` e `d∈{0,1}`, com perda `(θ−u)²+cd`. O desempenho pleno, sob as mesmas seis ações, vale zero com `u=θ,d=0`. É uma referência privilegiada. A medição binária após a ação acerta θ com probabilidade `q_idle` se `u=d=0`, `q_drive` se `|u|=1,d=0` e `q_probe` se `d=1`. O sinal após a última decisão tem valor zero no objetivo. O cenário com sensor adicional fornece uma medição condicionalmente independente antes de cada decisão, inclusive a primeira, sem preço adicional. O efeito calculado inclui essa leitura inicial.

As quatro políticas usam o filtro bayesiano exato. A política míope escolhe a menor perda imediata e não compra medições. MAP aplica o sinal mais provável saturado. Sondagem fixa compra a medição em todos os passos em que ela ainda pode ser aproveitada e minimiza o erro imediato do atuador. A política ótima por Bellman considera todo o horizonte. Valores e probabilidades foram calculados com frações racionais sem grade de crença.

Se `p=P(θ=+1|h)`, o envelope de custo instantâneo é `φ(p)=min(1,4p,4(1−p))`. A variância do estimador é `4p(1−p)`. Eles diferem porque as decisões de atuação são discretas e o estimador pode assumir qualquer valor em [−1,1]. O limite de sobreposição próprio vale `Σ E[2 min(p,1−p)]`, igual à soma das massas de sobreposição para priors equiprováveis, com a versão ponderada para outros priors. Cada termo vem de `inf_u [(u−1)²+(u+1)²]=2`. Os dois limites dependem dos históricos induzidos pela política.

Para um certificado válido para todas as políticas, ofereça gratuitamente em todos os passos o melhor canal `qmax=max q(a)`, sem obrigar qualquer atuação. Para qualquer `q∈[1/2,qmax]`, um sinal com acurácia qmax pode ser degradado invertendo a saída com probabilidade `(qmax−q)/(2qmax−1)`. Se `qmax=1/2`, todos os canais coincidem. Aplicar a degradação sequencialmente conforme as ações de uma política simulada reproduz suas observações conjuntas. Assim, o risco da decisão ótima no canal livre, `L=Σ E_qmax[φ(p_t)]`, é um piso para o custo de qualquer política original. Esta aplicação usa a ordem de Blackwell e a maior informação do agente relaxado. Para uma política fixa verificamos também

    J = Σ E φ(p_t) + Σ E[MSE(ação|p_t)−φ(p_t)] + c E Σ d_t.

No exemplo de desenvolvimento D1, T=6, prior 1/2, acurácias 0,52, 2/3 e 0,90, preço c=0,40 e sensor extra de acurácia 0,75.

| Política e canal | Custo J | RMSE de estimação |
|---|---:|---:|
| Míope, canal original | 6,00000 | 0,99801 |
| MAP, canal original | 7,58025 | 0,88254 |
| Sondagem fixa, canal original | 3,82964 | 0,54389 |
| Ótima causal, canal original | 2,82200 | 0,56002 |
| Ótima causal, sensor adicional | 2,25643 | 0,48646 |
| Oráculo privilegiado | 0 | 0 |

Para a política ótima original o piso de sobreposição próprio soma 1,568, o envelope posterior soma 1,95 e o custo de sondagem soma 0,872. O custo adicional de atuar fora do melhor atuador imediato foi zero nesse exemplo. O piso global relaxado vale 1,82964. O fato de ele superar 1,568 confirma que dois certificados podem usar informações diferentes. O intervalo entre o piso e o custo ótimo mede a folga daquele certificado. O valor ótimo exato vem da programação dinâmica.

A perda da política míope admite a decomposição aditiva 6 = 3,178 + 0,5655666 + 2,2564334. Os termos são respectivamente o ganho com o melhor algoritmo sob o mesmo canal, o ganho de acrescentar o canal definido e reotimizar, e a perda residual até o oráculo. Esta decomposição exige que as duas políticas ótimas possam ser calculadas ou certificadas.

## Validação e fronteira

O arquivo de desenho fixou quatro combinações de desenvolvimento e oito de validação antes da execução dos dois grupos. As combinações reservadas são testes de estresse de um mesmo modelo. Não constituem amostra aleatória de plantas industriais. Cada uma das 12 combinações foi avaliada com quatro políticas e dois instrumentos, gerando 96 resultados. Em cinco das oito combinações reservadas o ótimo causal reduziu tanto o custo esperado como o MSE médio de estimação ante a política míope. Houve empate nas duas métricas nas outras três. O acréscimo do sensor ao ótimo diminuiu estritamente o custo em sete das oito. Em V7 diminuiu o MSE sem alterar o custo.

Um segundo cálculo usou 8.192 episódios independentes por combinação reservada. Dentro de um mesmo episódio, as políticas compartilham o θ e os números uniformes que geram os canais. Os intervalos de 95% para diferenças médias são t pareados, e os da proporção com redução estrita simultânea usam Wilson. Em V1, a troca míope → ótima reduziu as duas perdas em 82,96% dos episódios, IC 95% [82,13%, 83,76%]. A probabilidade conjunta por episódio depende do acoplamento escolhido. Os valores esperados marginais exatos independem dessa escolha. Os intervalos são por comparação individual.

Para T=3 e parâmetros de D1, foram avaliadas todas as 279.936 árvores determinísticas `6^(1+2+4)`. As 32.274 triplas distintas em (custo, erro acumulado de estimação, energia ∑u²) contêm 46 triplas não dominadas. Há três pares não dominados se a energia é retirada; dois são vértices da fronteira convexificada permitindo sortear a política no início do episódio. A soma ponderada deixa de recuperar o ponto intermediário ao restringir a escolha a políticas determinísticas.

## LQG multivariável

O sistema é `xₜ₊₁ = A xₜ + B uₜ + wₜ` com `A=[[1,0],[c,0.9]], B=[0.6,0.1]ᵀ`. O custo em oito decisões contém `Q=diag(1,0)`, `Qf=2Q`, `R=0,2`. Os estados iniciais têm covariância `diag(1,9)`; o ruído de processo tem covariância `diag(0.03, 0.3)` no sentido das duas entradas diagonais 0,03 e 0,3. Um único sensor de ruído com variância 0,25 mede uma projeção do estado antes de cada comando. A recursão de Riccati dá `K_t, S_t`. Com `P_t` a covariância posterior de Kalman, a perda ante o oráculo é

    Σ tr[K_tᵀ (R+BᵀS_{t+1}B) K_t P_t].

Foi feita uma verificação independente por propagação dos momentos do estado verdadeiro e recomputação do custo original. As duas fórmulas coincidiram nas 76 combinações, com tolerância absoluta de 2×10⁻¹¹. Para c=0, girar o sensor do estado penalizado ao outro diminuiu o RMSE bruto global de 1,68168 a 0,79833 e elevou a perda ante o oráculo de 0,84104 a 9,56778. No segundo caso o estado penalizado é estruturalmente inobservável. Em c=0,25 a medição do segundo estado contém indício indireto do primeiro e a perda cai para 6,46199. A transformação de coordenadas `D=diag(1000, 0.1)` com fatores 1000 e 0,1 preservou as perdas calculadas pela métrica da tarefa. O exemplo usa estados adimensionais; para grandezas físicas, agregações de erro precisam de escalas explícitas.

## Reprodução

A execução original usou Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 e Matplotlib 3.10.8. Os cálculos são locais. Nenhuma API é utilizada. Execute no diretório desta frente.

```bash
python run_binary.py
python run_threshold.py
python run_lqg.py
python plot_results.py
python audit_results.py
```

| Arquivo ou grupo em `results/` | Conteúdo e unidades |
|---|---|
| `binary_totals.csv` | Um registro por cenário, instrumento e política. J, IAE, ISE e ITAE usam passo Δt=1. ITAE pondera por t iniciando em zero. Esforço, energia e saturação estão em unidades do atuador sintético. O RMSE usa a raiz do erro médio por decisão. |
| `binary_exact_rationals.csv` | Frações exatas para todas as quantidades racionais por política. |
| `binary_stages.csv` | Contribuições por passo, entropia do sinal oculto e informação adquirida em bits. |
| `binary_policy_tree_D1.csv` | Nós atingíveis da política ótima, suas massas e ações. |
| `binary_oracle_decomposition.csv` | Margem algorítmica, valor do canal adicional e residual. |
| `binary_pareto.csv` | Triplas Pareto exatas, projeção e vértices com aleatorização prévia. |
| `binary_validation_episodes.npz` | Chaves V1 a V8 com instrumento e política. Cada matriz tem 8.192 linhas com custo total e MSE médio do episódio. |
| `binary_paired_validation.csv` | Diferenças exatas, médias amostrais, intervalos pareados e proporção de melhora simultânea. |
| `binary_runtime.csv` | Tempo de parede das quatro avaliações e número de crenças resolvidas. O tempo inclui cache compartilhado por instrumento. |
| `gaussian_overlap.csv`, `gaussian_probe.csv` | Intervalo finito de SNR, sobreposição, MMSE e custo da política escolhida com cada objetivo. |
| `threshold_noise_sweep.csv`, `threshold_noise_decisions.csv` | Ganho, limiar, amplitude e custo. `nan` indica informação de Fisher regular não definida para o uniforme. |
| `threshold_vector.csv`, `threshold_counterexamples.csv` | Verificação de direções matriciais e dois contraexemplos às extensões fora das hipóteses. |
| `lqg_direction.csv` | Traços de Riccati, custo direto, RMSE por estado, erro de ação na mesma trajetória e conversão de coordenadas. |
| `audit.json` | Contagem da enumeração independente e versões executadas. |

Os códigos de quadratura gaussiana e não gaussiana usam precisão de ponto flutuante. Os testes de igualdade de distribuições e custo do POMDP usam números racionais. O banco LQG utiliza entradas sem saturação e a dinâmica binária não representa limites térmicos ou econômicos industriais. A transferência aos reatores exige modelos e comparações próprios.

Referências de enquadramento incluem a ordem de Blackwell para comparação de experimentos e o co-projeto LQG com sensoriamento. [Blackwell (1953)](https://doi.org/10.1214/aoms/1177729032) · [Tzoumas et al., ACC (2018)](https://www.georgejpappas.org/wp-content/uploads/2024/04/Paper252.pdf)
