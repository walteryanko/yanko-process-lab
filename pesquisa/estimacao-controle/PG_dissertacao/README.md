# Propilenoglicol — campanhas de controle em malha fechada

## Modelo e informação

As campanhas novas usam os balanços de `modeloCT.m` recuperados do acervo de 2019. No reator de seis estados com alimentações constantes e equilíbrio inicial conhecido, os inventários CA+CC, CB+CC e CM são constantes. A simulação evolui exatamente nas coordenadas CC, T e Tj. Há três verificações da igualdade entre as derivadas originais e as coordenadas reduzidas fora do equilíbrio e duas verificações do integrador contra DOP853. A temperatura da camisa e a do reator são medidas com desvios de 0,7 e 1,0 °F; CC só aparece na avaliação da simulação. O atuador é a vazão de resfriamento em lbmol/h, limitada a [50,3000]. O verdadeiro calor de reação, o viés do termopar e o atraso do atuador ficam ocultos do algoritmo. O guardião conhece o envelope de teste de calor até 1,10 do nominal.

Fonte do modelo: [modeloCT.m, revisão 165690c](https://github.com/walteryanko/yanko-process-lab/blob/165690cb13a5c4f903193bc2e8e5b1967594d916/research/darwin-observer/vendor/thesis_original/modeloCT.m). SHA-256 do blob MATLAB bruto d7b785681794850a4b78c2b8cfab2151f71b35b4d389efbf77383ecd8c10d086. A [dissertação de Brandão (2019)](https://dspace.sti.ufcg.edu.br/handle/riufcg/12684) descreve o sistema e os experimentos históricos.

## Campanhas novas

Cada episódio dura 1,8 h. O EKF recebe T e Tj a cada 0,015 h e propaga a covariância por linearização numérica. A planta integra cada amostra com três subpassos RK4. Um modelo mantém o calor nominal e outro estima um multiplicador de calor mediante passeio aleatório. O segundo design combina probabilisticamente os dois EKFs a partir da densidade gaussiana de cada inovação térmica. A probabilidade inicial de mudança é 0,03. A chance de passar do modelo fixo ao adaptativo por amostra é 0,002 e a de retornar é 0,01. Cada filtro preserva seu estado contínuo.

A cada 0,045 h são avaliadas cinco mudanças de vazão possíveis no primeiro bloco e três no segundo. Prediz-se por 0,36 h em 16 passos. A prévia do setpoint no controlador mantém o valor atual. Para cada sequência, o custo inclui o erro quadrático normalizado, o movimento da válvula e uma penalidade de ultrapassagem térmica. Os detalhes e os parâmetros comuns estão no código. Duas opções usam a distribuição sobre modelos. Uma minimiza a média ponderada dos dois custos e a outra prediz apenas a partir do estado e do calor médios. O supervisor de confirmação testa o próximo comando seguido de resfriamento máximo e usa a menor ultrapassagem prevista sobre 159,2 °F como prioridade. Ele verifica o caso com calor fixado em 1,10 do nominal e temperatura inicial estimada acrescida de 1,4 °F.

| Validação | Repetições | Arquiteturas | Total de trajetórias |
|---|---:|---:|---:|
| grade de movimentos | 4 cenários × 16 sementes | calor fixo ou adaptado × 1 ou 2 blocos | 256 |
| banco de filtros | 6 cenários × 32 novas sementes | fixo, adaptativo, banco com custo esperado | 576 |
| confirmação | 8 cenários × 32 outras sementes | 4 arquiteturas × com/sem supervisor | 2048 |

O movimento total TV é a soma das mudanças absolutas nos comandos, em lbmol/h. O IAE de CC verdadeiro usa mol·h/L e o RMSE de CC estimado usa mol/L. A razão agregada nas campanhas novas é a soma dos resultados do candidato dividida pela soma dos resultados do comparador. A mediana das razões só é usada na reanálise histórica. O denominador de TV pode ser nulo quando o regulador fixo mantém exatamente a posição inicial.

No teste de confirmação, banco com MPC no estado médio e supervisor teve IAE médio 0,138649, RMSE 0,008685 e TV 1.799,30. O EKF sempre adaptativo com mesmo controlador e supervisor registrou 0,139291, 0,010579 e 2.445,12. Ambos tiveram zero ultrapassagens de 160 °F nas trajetórias verificadas. O intervalo bootstrap percentil de 95% sobre a razão de somas, reamostrando as 32 sementes com todos os oito cenários mantidos, foi [0,9893, 1,0015] para IAE, [0,8117, 0,8295] para RMSE e [0,7128, 0,7601] para TV. No servo nominal o IAE aumentou 31% contra esse comparador. Com viés de termopar de +1 °F, o IAE caiu 32,5%. Esses limites quantificam apenas a variação de sementes na matriz de ensaio especificada.

O MPC por custo esperado teve IAE agregado 0,12% maior que o MPC no estado médio com os mesmos filtros e supervisor. Foram oito reduções simultâneas de IAE e RMSE em 256. A campanha não sustenta a necessidade de prever o custo completo de cada hipótese. Quando comparado aos seus próprios ensaios sem supervisor, o banco de custo esperado passou de 47 excessos a zero e aumentou o IAE agregado em 42,56%. A campanha não avaliou desempenho de bancada nem demonstrou contenção global.

## Reanálise de 22/11

A [planilha de 22/11](https://docs.google.com/spreadsheets/d/1LrcDo1_jh3Nils6f8AnA9iq9dMrBAYm8/edit) e o [relatório de 22/11](https://drive.google.com/file/d/17BE2pHb_r2nUIAswQ-RiOMTgxOSQ9Eui/view) documentam um teste distinto, que inclui o controlador por inversão da curvatura de CC e comparadores NMPC com e sem calor adaptativo. O arquivo episodios_pg.csv consolida as duas abas terminais da planilha e verifica a identidade das métricas do candidato de inversão comum às duas abas. A política retrospectiva escolhe antes do episódio qual controlador executar e usa apenas a informação de teto ativo. Os resultados são exatos para esse tipo de seleção porque ela aplica a mesma lei do início ao final de cada episódio. As condições de simulação desta base diferem das três campanhas novas. Nenhum resultado confronta diretamente as duas famílias nas mesmas condições.

No modo de validação mais restrito, a escolha de cada linha usa somente linhas de outras sementes e de outros ensaios. O seletor minimiza primeiro excessos de temperatura quando o teto está ativo e, depois, a média de max(IAE relativo, RMSE relativo) + λ × TV relativo. Para λ de 0,25 a 1, o resultado foi 451/576 ganhos duplos, medianas −8,98% de IAE, −50,97% de RMSE e −13,17% de TV contra UKF/NMPC nominal. Houve nove excessos em 96 episódios limitados. A inversão de curvatura fixa obteve 576/576 ganhos duplos nos mesmos dados e três excessos, com +69,49% de movimento mediano. A variante histórica com margem térmica adicional não é identificada nos dados tabulares dessas duas abas; seus resultados publicados no relatório anterior são independentes desta reanálise.

## Reprodução

Python 3, NumPy, SciPy e pandas. A extração opcional da planilha original exige openpyxl. Os arquivos CSV de entrada e de saída acompanham este pacote. Cada comando usa o diretório do seu próprio script.

```bash
python selecionar.py
OPENBLAS_NUM_THREADS=1 python pg_blocos.py
OPENBLAS_NUM_THREADS=1 python pg_banco.py
OPENBLAS_NUM_THREADS=1 python pg_banco.py --confirmacao
python incerteza_pg.py
```

O número reduzido de representações de comandos e a avaliação em lote são aproximações práticas. Nenhum algoritmo de multiplicação assintoticamente rápida foi usado. Estimação multimodelo e controle com blocos possuem antecedentes, incluindo Magill (1965), DOI 10.1109/TAC.1965.1098191, e Cagienard et al. (2007), DOI 10.1016/j.jprocont.2007.01.001.

## Contração da soma de caminhos

O preprint [Paths, trees and grids separate Valiant's hierarchy, versão de 24/11/2026](https://mathcommunity.github.io/oai-math-revised/papers/Paths-trees-and-grids-separate-Valiants-hierarchy-November-24-2026/paper.pdf), introdução e equação (1.1), descreve a soma de produtos de fatores locais. Em um caminho, a avaliação admite um produto de matrizes. Nesta aplicação numérica, cada aresta carrega o índice do modelo térmico, a matriz A é a transição entre os dois modelos e cada matriz diagonal L reúne as verossimilhanças gaussianas calculadas pelos EKFs. O algoritmo executa e normaliza a mensagem p(k) A L(k+1). Para H passos e m modos, a atualização densa usa ordem Hm² de operações nos pesos, enquanto a enumeração direta considera m^H caminhos. Essa equivalência é exata para a sequência de verossimilhanças fornecida pelos EKFs aproximados. O algoritmo não representa uma posterior exata dos estados contínuos de todo processo híbrido.

A rotina `verificar_contracao.py` compara a enumeração, o produto matricial e as probabilidades realmente usadas na simulação sobre 14 leituras após uma mudança de calor, no cenário regulatório +7%, semente 1901. O maior desvio nos 14 prefixos foi 1,56×10⁻¹⁵, com 16.384 caminhos no último prefixo. A validação requer `pg_banco.py --confirmacao` para gerar a sequência de emissões. A comparação testa o uso do produto sobre caminhos e independe de qualquer alegação de separação entre classes no artigo. A estrutura desta atualização também é a recursão forward conhecida em modelos de Markov ocultos.
