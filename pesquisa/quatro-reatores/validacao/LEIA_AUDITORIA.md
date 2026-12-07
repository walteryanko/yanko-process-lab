# Auditoria pareada das quatro campanhas

Os quatro finalistas, escolhidos por minimização da pior razão entre duas perdas médias no desenvolvimento, melhoraram as duas médias nos testes ordinários. Entre os 72 lotes da batelada, somente 29 melhoraram as duas perdas episódio a episódio. As duas constatações são compatíveis. As perdas do controlador de referência variam muito entre os três regimes da batelada.

## Seleção e conjuntos de avaliação

Uma segunda implementação de leitura e análise confirmou os quatro finalistas recalculando os escores exclusivamente a partir do desenvolvimento. As listas de sementes do teste e do desenvolvimento são disjuntas em cada processo. O arquivo `freeze_checks.csv` registra as verificações e hashes dos dados e das decisões. Para cada reator, o teste usa os mesmos perfis e sementes em todos os pares avaliados. Um gerador pode produzir trajetórias e ruídos diferentes de outro reator.

A neutralização usa 40 perfis independentes sorteados de uma família. No CSTR exotérmico e no Van de Vusse, a semente reinicia o mesmo gerador nos diversos cenários. Na batelada, um deslocamento de 100.000 por cenário cria fluxos distintos. O arquivo `audit.py` reamostra 20.000 vezes os blocos de sementes comuns nos dois primeiros CSTR e as sementes dentro de cada estrato na batelada. Para a neutralização, reamostra perfis inteiros. Os intervalos percentis de 95% descrevem a variabilidade sob os geradores adotados, condicionada às famílias de cenários, aos parâmetros, à escolha congelada e ao simulador. Cada intervalo na tabela é marginal. As extremidades inferiores são limites unilaterais aproximados de 97,5% por objetivo, ou simultâneos de pelo menos 95% por Bonferroni dentro de cada caso, sob a aproximação bootstrap. Com 12 blocos, os extremos permanecem sensíveis à amostra. As conclusões sobre os quatro reatores em conjunto são descritivas.

| Processo | Redução do RMSE, % [IC 95%] | Redução da perda de controle, % [IC 95%] | Episódios com as duas reduções | Famílias com as duas reduções médias | Pareto no conjunto testado |
|---|---|---|---|---|---|
| Exotérmico | 3,39 [2,78 a 3,94] | 31,74 [28,57 a 34,72] | 30/48 | 3/4 | Dominado entre 27 |
| Van de Vusse | 79,95 [77,12 a 82,61] | 43,26 [39,28 a 46,57] | 35/36 | 3/3 | Na fronteira entre 12 |
| Batelada | 76,66 [73,60 a 79,31] | 47,11 [31,09 a 58,59] | 29/72 | 1/3 | Na fronteira entre 9 |
| Neutralização | 72,01 [68,94 a 75,01] | 45,81 [41,67 a 49,22] | 39/40 | 1/1 | Na fronteira entre 20 |

Perda de controle é IAE nas três malhas de seguimento e perda terminal em fração de B, relativa ao ótimo numérico com o perfil real conhecido, na batelada. As duas colunas de reduções são razões de médias com igual peso entre cenários e dentro dos cenários. Numeradores e denominadores são disponibilizados em `holdout_summary.csv`. A fronteira só considera essas duas métricas e os pares avaliados no teste. Por exemplo, a variação total do atuador, disponível nos CSV por reator, pode mudar o conjunto preferido.

## O que muda quando se exige melhoria em cada cenário

Seja $R_{wc}(z)=\max_{s,j} \bar L_j(z,s)/\bar L_j(z_0,s)$. Um valor menor que um exige melhoria estrita em cada perda média de cada família. O finalista do exotérmico obteve 1,00106, o de Van de Vusse obteve 0,63727, o da batelada obteve 2,58579 e o do pH obteve 0,54191. Nenhum dos 27 pares no exotérmico nem dos 9 na batelada satisfaz essa exigência; a satisfazem 6/12 no Van de Vusse e 12/20 no pH. O teste ordinário do pH cobre somente uma família. Estas comparações no teste são diagnósticas e preservam os finalistas de desenvolvimento.

No exotérmico, a perturbação da concentração de alimentação aumenta em 0,106% o RMSE médio do finalista. O melhor valor conjunto depende da semente usada para seleção e da função de custo. Na batelada, os arrependimentos médios do finalista aumentam em 117,90% no regime de formação lenta e em 158,58% no de formação rápida. Diminuem em 67,18% no regime de perdas intensas. O resultado agregado da batelada requer declarar como os cenários foram ponderados.

## Interação estimador–controlador

Calculamos $\Delta_j=L_j(E_1,C_1)-L_j(E_1,C_0)-L_j(E_0,C_1)+L_j(E_0,C_0)$. Cada termo usa episódios pareados, com os ajustes efetivamente escolhidos para o componente. Na escala aditiva das perdas, valor negativo representa redução conjunta adicional à soma dos dois efeitos individuais. A conclusão depende da escala da perda e dos dois pares de referência escolhidos.

| Processo | Interação no RMSE, % da perda de referência [IC] | Interação no controle, % da perda de referência [IC] |
|---|---|---|
| Exotérmico | +0,47 [+0,35 a +0,61] | 0 [0 a 0] |
| Van de Vusse | −56,52 [−59,20 a −53,64] | +6,82 [+6,15 a +7,51] |
| Batelada | −0,67 [−1,08 a −0,31] | −57,09 [−70,72 a −44,35] |
| Neutralização | +2,47 [+1,30 a +3,68] | −8,01 [−13,34 a −3,79] |

No exotérmico, o PI selecionado usa o termômetro diretamente. Portanto, seu IAE independe do filtro. O filtro ainda serve à estimação da concentração. Um experimento adicional reproduziu os 48 perfis por gerador, fixando a medida e a ação realizada, e reaplicou os dois filtros. Na trajetória gerada pelo baseline, o RMSE foi 0,039870 e 0,038492 mol/L com os filtros original e final. Na trajetória gerada pelo par final, os mesmos filtros obtiveram 0,039709 e 0,038520 mol/L. A reexecução coincidiu com o RMSE da própria trajetória para os 96 pares de verificação. Aqui a avaliação com a mesma trajetória confirma a maior precisão média do filtro. As grandezas de interação acima continuam sendo características da malha, e não uma medida geral de qualidade intrínseca do observador.

## Estresses adicionais

| Processo e mudança | Redução do RMSE, % [IC] | Redução da perda de controle, % [IC] | Episódios com as duas reduções |
|---|---|---|---|
| Exotérmico, transferência térmica alterada e cargas combinadas | −1,26 [−5,19 a +2,18] | 48,25 [42,03 a 52,22] | 4/12 |
| Batelada, mudança cinética dentro do lote | 49,12 [39,71 a 56,24] | 6,20 [−4,05 a +17,10] | 11/24 |
| Neutralização, vazão ácida incerta somada às mudanças no tampão | −67,38 [−90,11 a −47,55] | 43,86 [36,48 a 50,28] | 4/40 |

Neutralização e exotérmico reutilizam sementes do teste ordinário nos mecanismos alterados. Os resultados dos dois regimes são dependentes. A comparação com o cenário ordinário requer preservar essa dependência.

## Reexecução

A partir da raiz do pacote, rodar com Python, NumPy e pandas.

```sh
python validacao/check_freezes.py
python validacao/audit.py
python validacao/replay_exotermico.py
```

O replay requer SciPy. Os CSV de auditoria são recalculados a partir dos dados já simulados. Os diretórios dos reatores contêm os programas que geram os próprios dados. A lista de candidatos tentados, os cenários e o orçamento de pesquisa condicionam a validade de qualquer comparação entre estratégias de seleção. As sementes replicam os distúrbios e medições. Um efeito causal de organizar a busca em várias equipes exigiria replicar a própria busca com e sem essa organização sob orçamento equivalente.
