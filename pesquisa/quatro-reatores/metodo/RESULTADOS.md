# Que parte do resultado depende da forma de procurar?

Na triagem inicial dos quatro processos, testar primeiro os estimadores sobre um controlador-base e depois testar os controladores com o estimador escolhido recuperou a mesma configuração que a busca exaustiva escolheu no desenvolvimento. O orçamento caiu de 16 para 7 pares no CSTR exotérmico, de 9 para 5 no Van de Vusse e na batelada e de 6 para 4 no pH. A ordem inversa recuperou a mesma escolha apenas no CSTR exotérmico quando iniciada na referência de cada caso. A comparação foi executada retrospectivamente sobre as grades iniciais, com as mesmas sementes, hiperparâmetros e orçamento por política dentro de cada reator. Os candidatos foram produzidos pelas equipes. A comparação entre seletores condiciona-se a essa escolha coletiva inicial.

## Desempenho no teste

S representa o pior dos dois custos relativos. S=1 corresponde ao valor do par de referência, S<1 implica queda das duas perdas e S>1 indica piora em pelo menos uma. A média da busca uniforme considera os subconjuntos possíveis sem reposição que incluem o mesmo par-base. A probabilidade na última coluna é a fração de sorteios que resultariam em redução conjunta das médias de teste. Não é a proporção de episódios em que houve melhoria.

| Reator | Pares visitados / disponíveis | S, estimador primeiro | S, controlador primeiro | E[S], busca uniforme | P(duplo ganho), uniforme |
|---|---:|---:|---:|---:|---:|
| CSTR exotérmico | 7 / 16 | 0,9654 | 0,9654 | 0,9714 | 98,3% |
| Van de Vusse | 5 / 9 | 0,6134 | 0,9765 | 0,6960 | 92,9% |
| Batelada | 5 / 9 | 0,5223 | 1,2562 | 0,8616 | 50,0% |
| Neutralização de pH | 4 / 6 | 0,6189 | 1,0000 | 0,6784 | 90,0% |

Na batelada, o controlador avaliado inicialmente com o estimador de referência favoreceu a realimentação de A. Ao fixar esse controlador, a busca subsequente melhorou o RMSE em 77,4%, mas aumentou a perda de rendimento terminal em 25,6% no teste. A ordem alternativa manteve o EKF cinético e revelou o benefício do controlador econômico que usa esse estado. Os resultados referem-se às **arquiteturas de triagem**. Hiperparâmetros refinados das equipes produzem resultados distintos.

## Uma condição suficiente verificável

Considere uma grade de E estimadores e C controladores, todos factíveis, e ordene o vetor F(e,c)=(máximo das duas razões, média das duas razões) lexicograficamente. Se um mesmo estimador e* minimiza F para cada controlador c, então

    min_{e,c} F(e,c) = min_c F(e*,c).

A prova segue comparando cada célula F(e,c) com F(e*,c), depois minimizando em c. Com minimizador único por coluna, ou regra de empate que sempre escolhe e*, dois percursos pela grade bastam. O primeiro compara os E estimadores em qualquer coluna; o segundo testa os C controladores na linha escolhida. O custo é E+C−1 combinações distintas. A existência de um estimador dominante por coluna é uma **condição suficiente**, verificável ex post em uma grade completa ou tratável como hipótese com testes-sentinela adicionais. Uma linha promissora obtida no primeiro percurso não certifica essa propriedade nas colunas inexploradas.

| Reator | Estimador vencedor em todas as colunas no desenvolvimento | Colunas confirmadas no teste |
|---|---|---:|
| Exotérmico | EKF com perturbação térmica | 4/4 |
| Van de Vusse | EKF com carga de alimentação aumentada | 3/3 |
| Batelada | EKF com parâmetros cinéticos | 2/3 |
| pH | Banco de hipóteses para a vazão de tampão, memória exponencial de 6 amostras | 3/3 |

Esta regularidade foi descoberta depois de examinar os resultados. Entre os quatro conjuntos de desenvolvimento, o estimador preferido em cada reator vence as 13 comparações condicionais. Nas mesmas colunas avaliadas com sementes novas, ele vence 12. A batelada sob realimentação de A é o contraexemplo externo. Nesse caso, o preditor resultou em S=1,1256 e o EKF cinético em S=1,2562. A diferença de ordem e o contraexemplo são propriedades do critério conjunto, das alternativas incluídas e das perturbações especificadas. O conjunto foi selecionado por conveniência e os reatores não formam uma amostra probabilística de processos.

## Reprodução

Partindo da raiz do pacote, após obter os episódios dos quatro reatores, executar:

    python metodo/batelada_grade_inicial.py
    python metodo/busca.py
    python metodo/condicao_colunas.py

O primeiro comando executa 648 episódios suplementares (9 células × 72 episódios) com os hiperparâmetros iniciais da batelada. As 72 linhas-base são verificadas contra a execução independente do estudo final. O valor de referência do otimizador informado, usado apenas na avaliação terminal, vem de batelada/episodes.csv. O segundo comando harmoniza as grades, verifica integridade dos cruzamentos e separação de sementes, aplica as duas políticas e calcula a distribuição exata da busca uniforme. A implementação combinatória foi conferida contra enumeração exaustiva em quatro tamanhos de grade e três posições do baseline em cada. O terceiro inspeciona vencedores por coluna e ponto inicial, preservando as escalas da referência em cada fase.

Os arquivos resultados_busca.csv e probabilidades_selecao.csv contêm os valores completos. O grade_inicial_harmonizada.csv traz razões por célula. condicao_colunas.csv e sensibilidade_inicio.csv documentam o diagnóstico estrutural. Os denominadores de normalização são as respectivas médias da referência no conjunto de desenvolvimento e no conjunto de teste. O resultado da busca aleatória inclui apenas a incerteza exata do sorteio condicional aos dados de simulação. Os três seletores com orçamento igual não implicam igual tempo ou custo de projeto, tokens de IA ou tempo por execução.
