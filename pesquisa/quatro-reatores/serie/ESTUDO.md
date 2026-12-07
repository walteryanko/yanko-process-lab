# Reator isotérmico de Van de Vusse

## Pergunta e dados publicados

Com um único sensor de concentração do produto B, podemos recuperar a concentração do reagente A enquanto controlamos a qualidade do produto? O artigo de Long, Polisetty e Gatzke (DYCOPS 2004) permite testar a pergunta em um caso com dois ramos de operação. A fonte aberta contém as equações (11–12), a composição da malha e as curvas de malha fechada da figura 2. A faixa de diluição é 0–200 h⁻¹. A referência começa em 1,1, passa a 1,0 em 0,1 h e a 0,8 mol/L em 0,5 h. A concentração de A na alimentação muda de 10 para 9 em 0,2 h e para 7 mol/L em 0,35 h. O artigo menciona 1,1 ao discutir o segundo distúrbio, embora a figura e a sequência de referência indiquem 1,0 nesse instante. Usamos a sequência do gráfico. A fonte tem dados gráficos de B e da diluição e não fornece trajetória de A nem o seu RMSE. [Long et al., trabalho original](https://skoge.folk.ntnu.no/prost/proceedings/dycops04/pdffiles/papers/93.pdf)

Os balanços são dA/dt = D(F − A) − k₁A − k₃A² e dB/dt = k₁A − (k₂ + D)B. D é a diluição em h⁻¹, F é a concentração de alimentação em mol/L, k₁ = 50 h⁻¹, k₂ = 100 h⁻¹ e k₃ = 10 L mol⁻¹ h⁻¹. A, B e F estão em mol/L. As reações A→B→C e 2A→Dᵖ competem pelo reagente. Dᵖ é o produto lateral. Usamos D exclusivamente para a diluição nas equações. A fonte parte da diluição de 181 h⁻¹ e informa B = 1,1. A solução estacionária obtida dos balanços dá B = 1,099893. A janela tem 0,7 h, com 350 decisões a intervalos de 0,002 h.

## Comparação determinística com a fonte

| Origem e política | IAE de B (mol·h/L) | Pico de B (mol/L) | RMSE de A (mol/L) |
|---|---:|---:|---:|
| Traço global publicado na figura 2 | 0,02544 | 1,50182 | Indisponível |
| Traço local publicado na figura 2 | 0,01874 | 1,09999 | Indisponível |
| Reconstrução OL + MPC terminal, planta contínua RK4 | 0,02965 | 1,54049 | 0,63246 |
| Reconstrução OL + MPC terminal, planta Euler implícito | 0,02946 | 1,48380 | 0,62978 |
| Finalista EKF aumentado + MPC de trajetória e movimento, planta RK4 | 0,01414 | 1,10000 | 0,06006 |

Os dois primeiros IAEs foram calculados dos vetores originais de desenho por integração retangular esquerda de 350 amostras. A conversão de unidades usou os marcadores dos eixos. Pontos intermediários simplificados no PDF receberam interpolação linear. A integração exata dos segmentos interpolados com referência em degraus dá 0,02524 e 0,01852. Estes valores medem a sensibilidade à integração da figura. O programa de digitalização confere o SHA-256 do PDF e extrai os vetores na quarta página. O arquivo de curvas já está no pacote.

Para reproduzir o controlador m=1, usamos correção aditiva da saída prevista pelo resíduo atual, preditor de 30 passos de Euler implícito e mínimo do erro terminal absoluto. Uma busca unidimensional em malha de 20 intervalos refina mínimos candidatos por seção áurea. O solver da fonte usa branch-and-reduce com limites de otimalidade. Nossa aproximação recuperou o salto de ramo no primeiro degrau e a concentração final, com RMSE de 0,01352 mol/L entre a curva de B reconstruída (RK4) e a curva global publicada. A discrepância de 16,6% no IAE impede tomar os valores da reconstrução como idênticos aos do artigo. As condições iniciais do simulador são o equilíbrio calculado. Diferenças nos valores representados no gráfico, integrador da planta, solver e desempates podem contribuir. Não identificamos sua contribuição individual.

O finalista reduziu o IAE nominal em aproximadamente 44,4% contra a curva global publicada e 24,5% contra a local. Os autores otimizam um custo **terminal** a cada decisão, enquanto aqui comparamos o **IAE de toda a trajetória**. Por isso o IAE integrado do algoritmo local da própria fonte é menor que o do global, embora o global tenha sido o que conseguiu atingir o primeiro patamar no ramo inferior. O ganho em RMSE nominal usa a reconstrução como referência.

## Busca, validação e medições

Cada par recebe somente B medido e o histórico de suas ações. A planta contínua usa RK4 com quatro subpassos por decisão. O modelo interno usa Euler implícito. Os estimadores são preditor em malha aberta (OL), EKF de dois estados, e EKF de três estados com passeio aleatório de F. A matriz de transição do EKF é o jacobiano analítico do passo implícito. Para o EKF usamos desvios padrão de processo 0,012 e 0,002 mol/L por amostra em A e B, ruído especificado do respectivo sensor com piso de 0,005 mol/L, e atualização de covariância de Joseph. F estimado é limitado a [4,15] mol/L. No finalista, o desvio padrão de processo do passeio aleatório de F é 0,07 mol/L por amostra. O par básico usa OL com F = 10 e MPC terminal da reconstrução.

Com D constante no horizonte, os MPCs minimizam |e₃₀| + w(Σⱼ|eⱼ|)/30 + m|D − D_anterior|/200. O erro previsto inclui a correção da saída por resíduo filtrado. O terminal da fonte usa w=m=0 e resíduo instantâneo. As variantes acrescentam custo da trajetória e suavização do resíduo (coeficiente 0,4 na inovação atual), com ou sem custo do movimento. O finalista usa w=1 e m=0,025 mol/L. O mol/L do último termo compatibiliza sua unidade com os erros de concentração.

Há três regimes de validação que retêm os dois degraus de composição do teste publicado. Em **ruído**, adicionamos ruído branco gaussiano de desvio padrão 0,006 mol/L a B. Em **cinética**, cada constante recebe independentemente um fator uniforme entre 0,94 e 1,06 por episódio e o ruído passa a 0,012 mol/L. Em **alimentação**, o nível inicial, os dois eventos de composição, seus instantes e os dois níveis de referência são variados nas faixas documentadas em campanha.py, e o ruído sobe para 0,020 mol/L. A equipe conhece a classe de cenários durante a busca. O teste contém novas realizações dessas classes. Todos os candidatos de uma chave cenário/semente recebem as mesmas perturbações exógenas, com ações específicas de cada política.

A fase inicial aplicou 3 estimadores × 3 controladores a três sementes por regime (81 episódios). O refinamento ampliou os parâmetros do vencedor inicial e reteve o par de referência, com 4 × 4 opções em três novas sementes por regime (144 episódios). Selecionamos pela menor das pontuações max(R_E,R_C), com desempate pela média das duas razões. R_E e R_C são razões entre a média de RMSE ou IAE do candidato e a do par básico no respectivo conjunto. A seleção foi gravada antes do teste. O teste cruzou quatro estimadores com três controladores em 12 sementes novas e três regimes (432 episódios, incluindo 36 por par). Os estados reais servem exclusivamente à simulação e à avaliação de erros. O RMSE é o do reagente A oculto; o IAE de B é a soma de erros verdadeiros absolutos multiplicada por 0,002 h. O tempo de CPU inclui planta, estimador, busca, registro em memória e métricas internas de cada iteração, excluindo inicialização, compilação e escrita de arquivos.

| Teste, média de 36 episódios por par | RMSE A (mol/L) | IAE B (mol·h/L) |
|---|---:|---:|
| OL + terminal | 0,60329 | 0,02967 |
| EKF aumentado final + terminal | 0,08549 | 0,02855 |
| OL + trajetória e movimento | 0,97976 | 0,01593 |
| EKF aumentado final + trajetória e movimento | 0,12098 | 0,01683 |

A redução média do finalista foi 79,95% em RMSE e 43,26% em IAE. Os intervalos percentis de 95% por bootstrap pareado em blocos de semente, mantendo juntos os três regimes, foram [77,17%; 82,52%] e [39,26%; 46,65%] em 10.000 reamostragens. Os dois erros caíram em 35 dos 36 episódios. O par com menor IAE entre os testados em validação foi OL + trajetória e movimento e o que minimizou RMSE foi EKF aumentado final + terminal. A aquisição conjunta teve um custo. A variação total de diluição subiu de 995,66 a 1347,64 h⁻¹ (+35,35%), e o tempo médio de CPU aumentou de 0,05867 para 0,07473 ms por passo nesta execução. A dose de ruído, a amplitude da discrepância do estado oculto e o horizonte de 0,7 h limitam a extrapolação.

| Regime | RMSE básico → final | IAE básico → final | Episódios com ambos menores |
|---|---:|---:|---:|
| Ruído | 0,63255 → 0,06692 | 0,03008 → 0,01578 | 12/12 |
| Cinética | 0,61476 → 0,20977 | 0,03154 → 0,01728 | 12/12 |
| Alimentação | 0,56255 → 0,08624 | 0,02738 → 0,01745 | 11/12 |

## Explicação e limites

No caso nominal a referência de 1,0 mol/L admite raízes de diluição 25,0 e 233,33 h⁻¹, estando a segunda acima do limite. O terminal salta de aproximadamente 181 a 24,4 h⁻¹ com inversão inicial na concentração. O finalista satura em 200, tolera um desvio de +0,06243 mol/L até o distúrbio de 0,2 h e recupera o alvo no ramo superior (~185,16 h⁻¹) com F = 9. Para F = 7, o maior B estacionário é 0,94828 a D ≈ 76,14 h⁻¹. A referência de 1,0 é então estacionariamente inviável. Ao cair a referência para 0,8, os dois ramos voltam a oferecer soluções. O critério que aceita erro temporário para limitar a excursão ganha no IAE desta sequência finita. Testamos essa explicação em um contrafactual fora da distribuição de seleção. Mantivemos F = 10 e o alvo de 1,0 desde 0,1 até 0,7 h, sem outros degraus nem ruído. O finalista ficou em D = 200 h⁻¹ e terminou com B = 1,06243. O RMSE ainda caiu de 0,02695 para 0,00471, mas o IAE aumentou de 0,01172 para 0,03754 (+220%). A reconstrução terminal atingiu B = 1,00000 com D = 25. A alteração da duração do patamar e a ausência da perturbação seguinte inverteram a conclusão de redução simultânea.

Sob diluição fixa conhecida, cinética conhecida e F aproximadamente constante, o jacobiano de (B, dB/dt, d²B/dt²) em relação a (A,B,F) tem determinante −k₁²D. Há informação local das duas concentrações ocultas para D > 0. Isso motiva acrescentar F ao estimador. Perturbações cinéticas podem ser confundidas com mudanças equivalentes da alimentação. O regime de cinética apresentou o maior RMSE do finalista, coerente com essa limitação.

Nos diagnósticos posteriores à seleção, reproduzimos a mesma trajetória de ações e medidas para os dois estimadores, congelando os efeitos de realimentação. No replay do par básico, OL e EKF final dão RMSE de 0,60329 e 0,08550; no replay da trajetória do finalista, 0,97357 e 0,12098. O EKF ajuda em ambas as distribuições de entrada. Retirar apenas o custo dos erros intermediários do controlador final aumenta o IAE de 0,01683 a 0,02786, porém reduz RMSE de 0,12098 a 0,08994 e TV de 1347,64 a 742,51. Retirar somente a suavização do resíduo eleva a TV a 2405,33. Os contrafactuais isolam a contribuição de termos específicos nas distribuições ensaiadas. O ensaio compara estratégias de estimação e controle, sem atribuir causalmente um efeito científico à identidade ou ao número de agentes que as propuseram.

## Reprodução

Em Linux com Python 3.12, NumPy 2.3.5, pandas 2.2.3 e um compilador C++17 (execução original com g++ 14.2), execute no diretório do estudo:

~~~sh
python campanha.py nominal
python campanha.py develop
python campanha.py test
python diagnosticos.py
python verificar.py
~~~

O solver é compilado em uma pasta temporária. Para reextrair as curvas da figura, baixe o PDF original e rode python digitize.py caminho/93.pdf com PyMuPDF instalado. O CSV de curvas fornecido é suficiente para reproduzir as demais etapas sem rede. episodios.csv contém as três fases e cada episódio da busca, ranking_test_diagnostico.csv contém todas as médias no teste, fonte_comparada.csv traz a comparação nominal, e os arquivos nominal_*.csv trazem trajetórias. O arquivo selecao.json identifica o finalista. ablation.csv e replay.csv documentam as verificações pós-seleção, bootstrap.csv fornece intervalos pareados, e patamar_longo.csv traz o contrafactual em que a melhora simultânea desaparece.
