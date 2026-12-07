# CSTR exotérmico A → B da APMonitor

## Questão e conclusão

A temperatura é medida por um termopar. A concentração residual do reagente precisa ser inferida; a jaqueta regula a temperatura. Entre as 26 combinações examinadas no desenvolvimento, a regra minimax congelou o EKF com viés de carga térmica e o PI de ganho 8. Nas quatro famílias de teste, os ganhos médios sobre uma reconstrução do caso-base foram 3,39% em RMSE de concentração e 31,74% em IAE de temperatura. O percurso da jaqueta aumentou 139,28%. O PI de ganho 8 já faz parte do material da APMonitor e sua lei de controle lê diretamente o termopar. Este resultado identifica um par eficaz para dois objetivos e permite decompor os ganhos.

Uma segunda decisão, tomada depois da primeira validação e testada em sementes ainda não utilizadas, admitiu tolerância de um ponto percentual no escore. Escolheu um EKF com viés térmico integrado a uma inversão dos balanços. Em 64 episódios novos, alcançou ganhos de 3,51% em estimação e 52,18% em controle frente à referência. Com distúrbios simultâneos e perda de troca térmica, os dois critérios deixaram de melhorar simultaneamente.

## Fonte aberta e reprodução

O manual do *Stirred Reactor Control Studio* estabelece os coeficientes agrupados, as condições, ganhos PI, ruído gaussiano de 0,15 K e período de 0,05 min. A documentação antiga contém rótulos divergentes nas unidades. Adotamos as convenções numéricas do Studio, mol/m³ para concentração e minutos para tempo. A referência bibliográfica atribuída pelo exemplo é Henson & Seborg, *Nonlinear Process Control* (1997). As figuras e números deste pacote foram produzidos pela reimplementação. Acesso em 23/11/2026.

- Manual, resultados publicados e cenários 1, 3, 4, 7, 9 e 10. https://apmonitor.com/apps/reactor/instructions.php
- Aplicação de origem. https://apmonitor.com/apps/reactor/index.php
- Equações em código aberto do exercício anterior. https://www.apmonitor.com/pdc/index.php/Main/StirredReactor
- Atribuição do modelo original. https://www.apmonitor.com/wiki/index.php/Apps/StirredReactor

| Quantidade ou ensaio | Valor documentado | PI4 da reprodução | Minimax, PI8 | Segundo estudo, inversão |
|---|---:|---:|---:|---:|
| Equilíbrio sob jaqueta a 300 K, temperatura (K) | 324,475 | 324,475443 | — | — |
| Mesmo ponto, concentração (mol/m³) | 0,87725 | 0,877253 | — | — |
| Caso 3, pico após referência 340 → 345 K | 347,3 K com PI4 e 346,3 K no caso 7 com PI8 | 347,201 K | 346,323 K | 345,492 K |
| Caso 4, pico após alimentação 350 → 365 K | 342,1 K com PI4 | 342,033 K | 341,138 K | 341,181 K |
| Caso 4, jaqueta final | cerca de 295,6 K, PI4 | 295,538 K | 295,367 K | 295,408 K |
| Caso 9, scorecard / IAE sobre a leitura (K·min) | 4,38 com PI4 e 2,69 com MPC | 4,540 | 2,924 | 2,262 |
| Caso 9, IAE sobre a temperatura verdadeira (K·min) | valor correspondente ausente no manual | 4,043 | 2,436 | 1,701 |
| Caso 9, RMSE de concentração (mol/m³) | valor correspondente ausente no manual | 0,004973 | 0,001032 | 0,000871 |

Os picos e índices locais são médias de dez sementes, 0 a 9. No caso 9 o setpoint sobe de 340 para 345 K em 1 min, a alimentação passa de 350 para 365 K em 5 min e o ensaio termina em 10 min. A coluna local sobre a leitura usa a soma do erro absoluto do termopar no início de cada período. O scorecard externo retém seu valor publicado. A realização do gerador de ruído e a computação exata do scorecard podem diferir. A comparação com o MPC publicado é descritiva. O PI e as condições de contorno tiveram reprodução independente, enquanto o código MPC/MHE original não foi reexecutado. A reimplementação do filtro linear usa covariâncias declaradas localmente. A seção do manual sobre o caso 10 documenta, em outra condição, RMSE de 0,040 e 0,119 após transferência da planta em excursão ao MPC, respectivamente com MHE e KF. Esse resultado pertence ao caso 10 e fica fora das razões apresentadas acima.

## Equações, informação e atuador

Para concentração C, temperatura T, jaqueta u e alimentação com concentração Cf e temperatura Tf, o modelo simulado é

$$
k(T)=7{,}2\,10^{10}\exp(-8750/T),\quad
\dot C=C_f-C-k(T)C,\qquad
\dot T=T_f-T+Hk(T)C+Ug(u-T).
$$

Os ganhos são H = 50 000/(1000×0,239) e U = 50 000/(100×1000×0,239), com g = 1 no nominal. A condição inicial das malhas é T = 340 K, C = 0,67598086 e u = 302,81809 K. A planta usa RK4 com quatro subpassos por amostra. O estimador opera causalmente no início da amostra, lê T com ruído e conhece o comando de jaqueta anterior. Nenhum estimador ou controlador recebe Cf, Tf ou g realizados. A faixa imposta ao comando é 250–350 K. O indicador térmico é o tempo amostrado acima de 400 K.

Estimadores iniciais: (i) KF do modelo linearizado a 340 K, discretizado com exponencial matricial e viés de entrada em passeio aleatório; (ii) EKF dos dois balanços; (iii) EKF com viés térmico aditivo em K equivalentes de jaqueta; (iv) EKF com viés de composição da alimentação. A covariância de processo discreta dos estados C,T é diag(0,0008², 0,035²). O ruído de medida tem variância 0,15². Os desvios de processo nominais do viés térmico e de alimentação são 0,5 K e 0,012 mol/m³ por passo. A inicialização, covariâncias anteriores e atualização encontram-se em campaign.py.

Controladores iniciais: PI com Kc 4 ou 8 e Ti = 4/3 min, ou inversão do balanço térmico com kp 6 ou 12 min⁻¹ e ki = 0,9 kp, com as unidades de tempo do integrador. A inversão calcula

$$
u=\operatorname{sat}\!\left[\hat T-\frac{350-\hat T+H k(\hat T)\hat C}{U}
-\hat b+\frac{k_p(r-\hat T)+k_i\int(r-\hat T)dt}{U}\right],
$$

em que b é a carga térmica estimada na escala da jaqueta. As leis PI e de inversão corrigem o termo integral quando o atuador satura. A grade inicial contém 16 pares completos. Observando apenas os dados de desenvolvimento, a equipe refinou o desvio-padrão do viés do EKF com 0,20 e 1,0 K e propôs adicionalmente uma mistura de três EKFs (sem carga, carga térmica, carga de composição), com pesos calculados pelas inovações, sob dois valores de probabilidade de troca. As oito combinações da mistura e as duas sintonias adicionais completam os 26 candidatos. A mistura favoreceu o controle por inversão, mas se mostrou menos precisa em concentração no agregado.

## Partição e índices

O horizonte é 10 min com 200 decisões. O desenvolvimento utiliza cinco sementes. A validação primária utiliza doze outras; o seguimento dezesseis adicionais. Cada semente determina amplitudes e ruído de todos os candidatos. Para toda a campanha estocástica, há incerteza inicial da concentração com desvio-padrão 0,014 mol/m³. As famílias têm pesos iguais.

| Família | Eventos |
|---|---|
| Servo | Setpoint ±5a K em 1 min e deslocamento contrário ∓8b K em 6 min |
| T de alimentação | +15a K em 1 min |
| C de alimentação | ±0,20a mol/m³ em 1 min |
| Combinado | Referência ±5a K em 1 min, alimentação +15b K em 5 min, depois ∓0,10a mol/m³ em 6,5 min |
| Estresse reservado | Referência ±5a, fator de troca térmica 0,88–0,96 em 2 min, +15b K em 4 min e ±0,22a mol/m³ em 6 min. Amplitudes a,b aumentadas em 35% |

a,b são independentes uniformes entre 0,72 e 1,23. Um sinal comum é sorteado por semente. Assim, as quatro famílias são repetidas sob uma semente relacionada. Os intervalos reamostram sementes inteiras com reposição (10 000 réplicas), mantendo as famílias juntas. Eles descrevem a incerteza de Monte Carlo para essas famílias e esse gerador.

O RMSE usa a concentração verdadeira e a estimativa posterior no mesmo instante. O IAE usa temperatura verdadeira e referência constante por intervalo, com integração trapezoidal entre a temperatura inicial e a final do intervalo. O índice TV soma os módulos dos incrementos de temperatura da jaqueta, incluindo o primeiro. TV é um indicador de movimentação, sem conversão para consumo de utilidades ou desgaste. Tempo de estimação e controle é medido conjuntamente com perf_counter_ns, excluindo a integração da planta e I/O. Um segundo processamento com o dobro dos subpassos da planta para um episódio de referência e do vencedor alterou o IAE por menos de 8×10⁻⁹ K·min e o RMSE por menos de 8×10⁻¹² mol/m³. Esse diagnóstico de convergência é localizado.

## Resultado primário e ablações

Denotando por E e C as razões entre as médias do candidato e da referência para RMSE e IAE, respectivamente, o critério de desenvolvimento minimiza max(E,C). O desempate segue a ordem determinística dos pares avaliados; o mínimo foi único. O custo de atuação fica fora do objetivo. A seleção final do desenvolvimento foi EKF-heat:0.20 + PI-fast, com escore 0,968497. O par de referência usa o filtro linear com viés e PI4. Este exerce o controle independentemente do filtro.

| Par | RMSE validação (mol/m³) | IAE validação (K·min) | TV (K) |
|---|---:|---:|---:|
| KF linear + PI4 | 0,039870 | 3,22423 | 211,38 |
| EKF do finalista + PI4 | 0,038492 | 3,22423 | 211,38 |
| KF linear + PI8 | 0,039709 | 2,20080 | 505,78 |
| EKF do finalista + PI8 | 0,038520 | 2,20080 | 505,78 |
| EKF com viés σ=0,5 + inversão 12 | 0,038514 | 1,56286 | 318,65 |
| EKF sem viés + inversão 12 | 0,040184 | 8,79892 | 143,94 |
| Mistura com probabilidade de troca 0,002 + inversão 12 | 0,048200 | 1,38893 | 220,70 |

A redução primária de RMSE foi 3,39% [2,79; 3,93] e a redução de IAE foi 31,74% [28,57; 34,75]. O par primário melhorou ambos em 30 de 48 episódios e teve 0,146% das amostras no limite de jaqueta; a referência não saturou. Todos os episódios desses dois pares permaneceram abaixo de 400 K nos instantes amostrados. O tempo médio instrumentado por passo foi aproximadamente 5 e 24 µs na reprodução e no finalista. O custo de inicialização e o período de simulação não integram esse tempo.

A troca do filtro preservou exatamente o IAE sob um PI específico, verificação direta da lei implementada. No sentido oposto, a troca do PI modifica o caminho da planta e o erro da estimação. O ramo térmico ao ser usado pela inversão reduziu o IAE de 8,799 para 1,563 contra o EKF sem esse viés. Este ensaio suporta a explicação de que a informação sobre a carga, combinada com a função que usa essa informação, permite calcular melhor o termo de compensação. No desenvolvimento havia quase empate em RMSE entre o minimax e a inversão; uma diferença de 0,000037 mol/m³ no RMSE médio carregou a decisão em favor do PI rápido. O primeiro teste foi preservado.

## Seguimento com nova amostra e nova regra de decisão

Após a leitura do primeiro teste, estipulou-se um segundo critério com tolerância ε = 0,01 no escore minimax; entre soluções até ε do menor escore de desenvolvimento, escolheu-se o menor IAE de desenvolvimento. A margem foi uma escolha metodológica ilustrativa da equipe. Define a resolução de seleção e não representa especificação industrial nem margem de equivalência estatística. O modelo e a primeira conclusão permaneceram registrados, e dezesseis sementes inéditas verificaram a hipótese consequente. A escolha foi o EKF com σ = 0,5 K e inversão com kp = 12 min⁻¹; lista e regra em follow_on_frozen.json.

| Estratégia | RMSE (mol/m³) | IAE (K·min) | TV (K) |
|---|---:|---:|---:|
| Referência | 0,040110 | 3,27787 | 212,16 |
| Minimax original | 0,038677 | 2,33899 | 506,47 |
| Regra com ε | 0,038703 | 1,56761 | 317,88 |

O ganho em IAE da segunda estratégia frente à referência foi 52,18% [50,45; 53,85] e em RMSE foi 3,51% [3,00; 4,00]. Sua TV subiu 49,83%. Com a mesma inversão, o filtro linear atingiu IAE 1,574 e RMSE 0,039952. O IAE adicional entre este e o EKF foi pequeno. O estudo não identifica um privilégio geral dos filtros não lineares.

## Limitação estrutural e teste de estresse

O calor de reação é proporcional a k(T)C. Portanto, o termopar revela a concentração através do balanço de energia. Contudo, uma alteração desconhecida de Tf ou de U pode produzir parte da mesma resposta. Em equilíbrio, a T,u fixos e estados constantes, crescimentos de C podem ser compensados por outra carga térmica, enquanto mudanças de Cf preservam o balanço de matéria. Durante transientes a informação temporal pode discriminá-los; a excitação, o ruído, e a hipótese escolhida para as perturbações determinam a precisão prática. Esta análise é uma explicação local, não uma prova de não observabilidade para todo o sistema.

| Protocolo reservado | RMSE ref. → selecionado | IAE ref. → selecionado |
|---|---|---|
| Estresse primário, 12 sementes, minimax | 0,098265 → 0,099500 | 8,834 → 4,572 |
| Estresse no seguimento, 16 sementes, minimax | 0,096871 → 0,098528 | 9,579 → 4,635 |
| Mesmo estresse e sementes, regra com ε | 0,096871 → 0,099999 | 9,579 → 2,284 |

Os intervalos para o ganho em RMSE no primeiro e no último estresse são [−5,10%; +2,15%] e [−7,09%; +0,35%]. O efeito negativo pontual não demonstra piora estatística neste protocolo, e o ganho simultâneo sob estresse não foi corroborado. A precisão limitada é especialmente evidente quando só a alimentação em concentração muda: no teste primário, RMSE 0,118611 na referência e 0,118737 no finalista, contra 0,005791 e 0,001812 na família servo. Aumentar a agressividade também compra desempenho com deslocamento adicional da jaqueta.

## Reprodução e dados

Em Python 3.12, com NumPy, SciPy, pandas e Matplotlib, execute nesta pasta:

```bash
python campaign.py development
python campaign.py refinement
python campaign.py validation
python follow_on.py
python summarize.py
python figura.py
```

As fases de campaign.py também podem ser executadas com `python campaign.py all`. Os CSVs identificam a combinação, a família e a semente. development.csv contém a grade inicial. refinement.csv contém candidatos adicionais sobre as sementes de desenvolvimento. validation.csv inclui 27 pares: os 26 de desenvolvimento mais o cruzamento de ablação EKF-heat:0.20 + PI-source. stress.csv inclui os quatro pares de ablação. published_conditions*.csv documentam a comparação nominal. follow_on.csv registra o segundo bloco prospectivo e seu estresse. confidence.csv informa incerteza e sinal do ganho. Os arquivos trace_*.csv registram a semente zero para os casos aproximados do manual; a figura apmonitor_resposta.png complementa a interpretação. Os comandos dão os mesmos índices por semente; os tempos por passo dependem da máquina e da carga.
