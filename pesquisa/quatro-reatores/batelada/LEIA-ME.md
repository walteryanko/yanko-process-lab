# Batelada com produto intermediário e controle de temperatura

## Reprodução nominal

O exemplo aberto do APMonitor maximiza a concentração terminal do intermediário B em uma batelada A → B → C. Em tempo normalizado t ∈ [0, 1], as equações são dA/dt = −k₁A², dB/dt = k₁A² − k₂B e dC/dt = k₂B. A temperatura T ∈ [298,398] K fixa k₁ = 4000 exp(−2500/T) e k₂ = 620000 exp(−5000/T). A condição inicial é (1,0,0). O código fonte utiliza 501 pontos GEKKO, colocação com três nós e DCOST = 10⁻⁶. A página publica B(1) = 0,6108. Não especifica ruído, observador nem RMSE. [APMonitor, Batch Reactor Optimization](https://www.apmonitor.com/wiki/index.php/Apps/BatchReactor)

Nosso integrador usa a solução exata para A a T constante e quadratura de Gauss de três pontos para a convolução de B. O controle é constante por intervalo. CasADi calcula o gradiente, L-BFGS-B limita T e maximiza exclusivamente B(1). Uma segunda integração pelo DOP853 verifica cada perfil a tolerâncias relativa 10⁻¹¹ e absoluta 10⁻¹³. A penalidade de movimentos da implementação da fonte e a parametrização das ações diferem.

| Intervalos | B(1) desta simulação | B(1), DOP853 | Diferença ao valor publicado |
|---:|---:|---:|---:|
| 20 | 0,610453738 | 0,610453773 | −0,000346262 |
| 40 | 0,610664187 | 0,610664188 | −0,000135813 |
| 80 | 0,610776282 | 0,610776282 | −0,000023718 |
| 160 | 0,610797017 | 0,610797017 | −0,000002983 |

Com 40 intervalos, o par de referência e o par escolhido produzem ambos B(1) = 0,610664187 no mesmo lote nominal sem ruído. Com 160, o resultado arredondado a quatro casas coincide com o publicado. A auditoria independente por controle ótimo indireto fornece outra verificação no diretório de auditoria deste pacote.

## Experimento criado para a campanha

O objetivo econômico da fonte orienta a medida de controle. Para cada lote, um oráculo conhece A(0) e os multiplicadores cinéticos de todos os intervalos. Otimiza as 40 temperaturas em caixa a partir da receita nominal e fornece uma solução estacionária de referência. O arrependimento é B_oráculo(1) − B_par(1), sem truncamento. Todos os pares enfrentam o mesmo oráculo, a mesma carga, as mesmas cinéticas e os mesmos ruídos dentro do lote. Não há prova de ótimo global em cada lote. Entre as 864 execuções finais, o menor arrependimento foi 6,8×10⁻⁷ e o maior módulo de componente do gradiente projetado do oráculo foi 4,7×10⁻⁹ na coordenada de temperatura reescalonada.

O RMSE de B na trajetória usa as 41 estimativas após a atualização causal disponível em cada instante, incluindo os dois extremos. Há 41 medidas gaussianas de A (σ = 0,008) e seis ensaios de B (σ = 0,012), em t = 0, 0,2, 0,4, 0,6, 0,8 e 1,0. Nenhuma política conhece os parâmetros verdadeiros. A, B e os erros estão em concentração relativa à carga nominal. Para lotes com A(0) ≠ 1, B(1) não equivale diretamente à fração da carga real convertida em B. Não há balanço de energia da camisa neste benchmark. Os custos de aquecimento e a dinâmica dos instrumentos não entram na simulação.

Em todos os lotes perturbados, A(0) é uniforme em [0,86; 1,14]. Cada faixa abaixo corresponde a sorteios uniformes independentes do valor inicial. O script desloca deterministicamente a semente por cenário, de forma que números iguais em cenários diferentes não reproduzem o mesmo episódio.

| Regime | Multiplicador de k₁ | Multiplicador de k₂ |
|---|---|---|
| Formação rápida | 1,08–1,34 | 0,76–1,03 |
| Formação lenta | 0,68–0,94 | 1,02–1,28 |
| Perda intensa | 0,92–1,13 | 1,28–1,58 |
| Mudança dentro do lote, teste externo sintético | 0,87–1,16 | inicia em 0,75–0,95 e multiplica por 1,55–1,90 no meio do lote |

Testamos três estimadores. O preditor propaga A e B sem correção. O EKF de cinética fixa incorpora ambos os instrumentos, com desvios-padrão de processo por passo de 0,0015 e 0,0025 em A e B. O EKF aumentado estima A, B e os logaritmos dos dois fatores cinéticos. Seus desvios de processo são 0,0004, 0,0006, 0,001 e 0,002. Restringimos os fatores estimados ao intervalo [0,4; 2,5]. A covariância inicial diagonal usa desvios 0,14 para A e 0,001 para B nos dois EKFs. No aumentado os dois logaritmos partem de zero com desvio escolhido no desenvolvimento.

A receita nominal usa as temperaturas já otimizadas para o lote de referência. O controle proporcional corrige T por 65 vezes o desvio entre A estimado e sua trajetória nominal, em K por unidade normalizada. O controle econômico escolhe um deslocamento constante para toda a receita restante no horizonte final da batelada. Busca primeiro valores de −42 a +42 K em passos de 6 K, depois ±6 K em torno do melhor, a cada 1 K, e limita o deslocamento a ±45 K e T a [298,398] K. Mantém o deslocamento até o replanejamento seguinte. Cada previsão usa apenas as últimas estimativas de estado e cinética disponíveis. O oráculo entra exclusivamente na avaliação.

O cruzamento 3×3 foi triado em 3×6 lotes (sementes 100–105). Selecionamos o menor máximo das duas razões entre médias, normalizadas por EKF fixo + receita. O desempate utiliza a média das razões. Inicialmente o período do controle econômico era cinco passos e σ inicial dos logaritmos era 0,22. A estrutura escolhida foi o EKF aumentado com controle econômico. Nos 3×6 lotes novos de refinamento (sementes 200–205) testamos três desvios (0,12, 0,22, 0,38) e três períodos (2, 5, 8). A configuração congelada usou σ = 0,38 e período 2. Este ponto coincidiu com a borda da grade. O teste primário cobriu 3×24 sementes novas (900–923) e o teste de mudança intralote, 24 sementes independentes (1900–1923). O fatorial de ablação final conserva os hiperparâmetros do par selecionado ao trocar apenas um dos componentes.

## Resultados no teste primário

| Estimador | Controle | RMSE de B | Arrependimento terminal |
|---|---|---:|---:|
| Preditor | Receita | 0,041022 | 0,0020790 |
| Preditor | Realimentação de A | 0,041022 | 0,0020790 |
| Preditor | Econômico | 0,041022 | 0,0020790 |
| EKF fixo | Receita | 0,036444 | 0,0020790 |
| EKF fixo | Realimentação de A | 0,036555 | 0,0024753 |
| EKF fixo | Econômico | 0,036529 | 0,0022866 |
| EKF aumentado | Receita | 0,008667 | 0,0020790 |
| EKF aumentado | Realimentação de A | 0,008696 | 0,0026068 |
| EKF aumentado | Econômico | 0,008507 | 0,0010996 |

O par selecionado diminuiu o RMSE em 76,66% (IC95% 73,59–79,30) e o arrependimento em 47,11% (31,54–58,59). São 10 mil reamostragens pareadas com reposição, estratificadas por regime. Os intervalos descrevem a variação entre os lotes sintéticos do desenho. Nas amostras sem ensaio de B, o RMSE médio passou de 0,037822 a 0,008732. B(1) subiu apenas de 0,599946 a 0,600926 ante média do oráculo de 0,602025, um ganho relativo de 0,163% em produto terminal. A variação total média da sequência de T passou de 58,10 para 71,31 K. A cronometragem no executor indica cerca de 0,065 e 0,143 ms por intervalo de simulação, respectivamente, incluindo observação, propagação da planta e decisão. Exclui otimização prévia do oráculo e receita.

| Regime, 24 lotes cada | RMSE ref. → par | Arrependimento ref. → par | Episódios melhores nos dois |
|---|---|---|---:|
| Formação rápida | 0,040756 → 0,008642 | 0,000268 → 0,000694 | 5 |
| Formação lenta | 0,054777 → 0,007875 | 0,000349 → 0,000761 | 6 |
| Perda intensa | 0,013800 → 0,009003 | 0,005620 → 0,001844 | 18 |
| Mudança intralote, teste adicional | 0,018975 → 0,009656 | 0,008404 → 0,007883 | 11 |

A redução média absoluta de arrependimento depende do regime de perda intensa, no qual o aquecimento destrói B mais depressa por meio de k₂. Os outros dois regimes já tinham receitas próximas do seu ótimo. O ruído e a movimentação adicional fizeram o arrependimento crescer nesses dois grupos. Somente 29 dos 72 lotes do teste primário apresentaram melhora simultânea estrita. Reduzir o RMSE sem acoplar essa informação à estratégia de temperatura manteve o arrependimento idêntico ao da referência. Acoplar a otimização a um EKF de cinética fixa elevou o arrependimento médio em 9,98%. Sob mudança intralote, a redução média de arrependimento de 6,20% apresentou IC95% de −4,11% a 17,07%. O mecanismo causal exato de cada episódio pode exigir ensaios de perfil fixo e instrumentação independente.

Como ablação exploratória após o teste, retiramos todos os ensaios de B nos mesmos 72 lotes, mantendo a medição de A, a arquitetura e os parâmetros. O RMSE do par cresceu de 0,008507 a 0,013078 e o arrependimento de 0,001100 a 0,001782. A evolução de A é independente de k₂ no modelo. Portanto as medidas de A, isoladamente, não identificam este fator. A retirada de B também elimina correções diretas do próprio estado, de modo que o efeito agregado não separa esses dois canais.

## Reprodução dos arquivos

No ambiente usado foram executados Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 e CasADi 3.8.2. Dentro desta pasta, os comandos abaixo recriam a seleção, os testes e os diagnósticos.

```bash
python run.py --stage dev
python run.py --stage test
python diagnostics.py
```

`development.csv` contém os episódios de desenvolvimento. Na fase de refinamento o baseline é repetido para cada variante. `freeze.json` registra a seleção. `episodes.csv` contém todas as trajetórias finais resumidas por episódio e par. A chave é (phase, scenario, seed, estimator, controller). `rmse` e `regret` são as métricas primárias. `iae_nominal` mede o desvio de B em relação à trajetória nominal e é apenas um diagnóstico, pois a função econômica original depende de B(1). `paired.csv` guarda intervalos de incerteza e contagens. `example_trajectory.csv` mostra o par escolhido e a referência no primeiro lote de formação lenta da validação. `nominal_refinement.csv`, `nominal_trajectory.csv` e `nominal_closed_loop.csv` documentam a comparação numérica com a fonte.

## Segundo estudo, proteção do pior regime

Os resultados por regime da validação principal motivaram uma nova hipótese. Se a correção térmica for parcial e a projeção de produção justificar o movimento, a perda em lotes já próximos do seu ótimo poderá diminuir. Os três regimes permanecem rótulos usados na avaliação. O controlador não recebe o rótulo durante o lote.

Seja δ o deslocamento recomendado pelo controle econômico e Ŷ a previsão de B terminal a partir do estado estimado, limitada a T ∈ [298,398] K. O segundo controlador usa δ_efetivo = αδ quando Ŷ(αδ) − Ŷ(0) > ε. Nos demais casos usa zero. Triamos o produto cartesiano α ∈ {0,35; 0,65; 1} e ε ∈ {0,00025; 0,00075; 0,0015; 0,003; 0,006}, mais a política integral inicial e a receita sem correções. O EKF continua com os parâmetros congelados no primeiro estudo. Selecionamos o menor valor de max_s média_s(arrependimento)/média_s(arrependimento da referência), com desempate pela razão geral de arrependimento, seguida da razão geral de RMSE. As 17 políticas foram avaliadas nos 36 lotes das antigas fases de triagem e refino. O primeiro holdout informou a hipótese estrutural. A decisão sobre α e ε usou os 36 lotes de desenvolvimento.

O estudo escolheu α=0,35 e ε=0,00025. Antes de abrir 96 lotes inéditos (sementes 3900–3931 por regime), os parâmetros foram gravados em `secondary_freeze.json`. Uma nova amostra permite avaliação separada dessa hipótese específica. Ela não garante generalização para outras distribuições. O teste não reavaliou a mudança intralote.

| Indicador nos mesmos 96 lotes | EKF fixo + receita | EKF aumentado + econômico integral | EKF aumentado + econômico com correção parcial e limiar |
|---|---:|---:|---:|
| RMSE médio | 0,035646 | 0,008466 | 0,008505 |
| Arrependimento médio | 0,0021360 | 0,0009896 | 0,0012977 |
| Redução de arrependimento, formação rápida | — | −15,89% | 30,42% |
| Redução de arrependimento, formação lenta | — | −24,84% | 43,22% |
| Redução de arrependimento, perda intensa | — | 69,61% | 39,78% |
| Variação total média de T (K) | 58,10 | 71,63 | 62,22 |
| Lotes com redução estrita dos dois erros | — | 35/96 | 56/96 |

No segundo holdout, o ganho médio do par conservador alcançou 76,14% no RMSE (IC95% 73,57–78,43) e 39,24% no arrependimento (34,48–43,55). Os três intervalos individuais do ganho de controle ficaram acima de zero, respectivamente [14,43; 41,61]%, [28,72; 53,79]% e [34,36; 44,69]%. No grupo de perda intensa o ganho de estimação pontual foi 18,51%, com intervalo de −0,52% a 33,49%. Os intervalos individuais não recebem ajuste para multiplicidade. Os ganhos médios de grupo coexistem com lotes individuais sem melhoria. A política integral conservou a vantagem em arrependimento médio global. A troca de critério de seleção ajudou a identificar outra política com menor risco observado de degradar um dos três grupos.

```bash
python secondary.py dev
python secondary.py test
python secondary_intervals.py
```

`secondary_dev_summary.csv` registra as 17 alternativas candidatas. `secondary_test_episodes.csv` guarda as trajetórias finais resumidas. `secondary_intervals.csv` traz intervalos e contagens. Os scripts leem os arquivos da primeira fase.
