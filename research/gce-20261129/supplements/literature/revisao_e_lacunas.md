# Evidência de prioridade e lacunas matemáticas

**Yanko ProcessLab · GCE · 29 de novembro de 2026**

A revisão recuperou formulações anteriores para três peças centrais da campanha. A diferença entre minimizar antes ou depois de condicionar já é valor da informação em teoria de decisão. A escolha de ações correntes pela média posterior do custo de Bellman de informação completa já é o relaxamento QMDP. E o custo quadrático LQG já pondera a incerteza do estado de acordo com a ação que ela altera. Uma contribuição publicável precisaria demonstrar algo adicional, por exemplo um certificado computável e quantitativo para o par sensor térmico–reator, com uma intervenção capaz de alterar a decisão.

## O que foi efetivamente verificado

Esta é uma revisão dirigida de anterioridade. A matriz CSV contém 54 registros, com problema, hipóteses, formulação, teorema, resultado, limitação, relação com GCE, lacuna no recorte e referência. A referência está desdobrada em citação bibliográfica, DOI quando confirmado e URL. O estatuto distingue artigos, anais, livros, tese, revisão e preprints. A coluna de lacunas expressa a interpretação da campanha sobre o que cada trabalho cobre.

No arquivo de buscas estão 156 expressões distintas recuperadas dos metadados, associadas a 727 pares expressão–URL distintos. Checagens posteriores de dados editoriais e a busca de citações que recuperou A54 aparecem abaixo e não entram nessa contagem. A contagem inclui registros repetidos entre consultas, cópias do mesmo estudo e resultados descartados. Não equivale a 727 trabalhos lidos. As buscas combinaram portais públicos de periódicos, repositórios dos autores, anais, arXiv e busca de texto em artigos. Os registros das fontes e os resumos foram inspecionados, com verificação no texto integral dos argumentos que mais ameaçam uma alegação de prioridade. Os trechos mais importantes foram verificados nas expressões matemáticas das fontes de A07/A08, A16–A18, A34, A36, A40 e A41. A data-limite da consulta foi 29/11/2026. Indexação incompleta, trabalhos não publicados, literatura sem metadados recuperáveis e bases por assinatura limitam a conclusão negativa.

## Mapa da pergunta ao precedente mais próximo

| Questão | Prioridade estabelecida | Questão que permanece para o ProcessLab |
|---|---|---|
| Que erro importa para o controle? | Em LQG, covariância ponderada por ganhos de Riccati. Fora de LQG existem representações orientadas à tarefa e Hessianas de custo para parâmetros. A12–A17. | Conseguir uma margem validada para o valor de uma medição de **estado** no reator com restrições e horizonte real. |
| Informação muda quando se atua? | Efeito dual clássico (A11), controle dual preditivo (A21), trajetórias por Fisher (A29) e sonda com perdas acumuladas em exemplo recente (A35). | Quantificar o benefício sob as mesmas restrições e distinguir excitação, observação espontânea e nova medição. |
| Existe limite sob informação parcial? | Experimentos binários, limites de Bayes e programação dinâmica em crenças (A01–A10). A34 caracteriza decisão ambígua pontual. | Gerar um par físico de históricos explicitamente compatíveis e ações ótimas verificáveis que se excluam para o mesmo objetivo de processo. |
| Pode haver limite sobre toda política causal? | A18 usa leis de históricos dependentes da política e incompatibilidade de decisões. A51 justifica mudança de medida para amostragem adaptativa num modelo de braços. | Uma cota uniforme envolve o supremo da separabilidade sob todas as políticas admissíveis ou uma simetria estrutural provada. Um ensaio com entrada fixa cobre somente seu desenho. |
| Onde termina uma aproximação local? | Observabilidade funcional não linear (A24), Gramianos locais/empíricos (A25), PCRB (A26) e geometria diferencial (A27, A31). | Provar que a direção local integra uma fibra invisível e decidir se a ação ainda varia ao longo dela. |
| O que conta como nova arquitetura? | O controle em crenças, os gargalos de informação, a alocação de sensores e o min–max MHE–MPC já aparecem em A06–A08 e A11–A22. A33 faz coprojeto multiobjetivo em 2026. | Uma nova lei precisa superar um comparador adequado na mesma filtragem e demonstrar o que a arquitetura anterior não explicava. |

## O caso que mais restringe a reivindicação de originalidade

Em novembro de 2026, Meng, Austin e Achim já formularam a perda condicional de uma decisão como a diferença entre a menor perda média e a média das perdas mínimas por estado. Para ações finitas, ela é zero quando existe uma ação ótima quase certamente no posterior. Eles quantificam perdas com duas regiões de ótimos incompatíveis e demonstram uma expressão exata para a decisão binária. O problema fixa uma distribuição de histórico e estado para a decisão considerada. Uma demonstração que reorganize essa mesma perda não estabelece prioridade. As provas constam da seção 3.1. [Preprint A34](https://arxiv.org/abs/2611.20970)

Para uma dinâmica causal, somar resíduos de Bellman do ótimo de informação completa é uma aplicação do princípio de diferença de desempenho. O passo corrente que ignora a informação futura retém o limite QMDP. Recolocar a distribuição de ocupação da política é indispensável, mas também tem precedente. A dificuldade prática é certificar o ótimo de estado completo no custo original e controlar seus resíduos de aproximação. [Diferença de desempenho A09](https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/KakadeLangford-icml2002.pdf) · [Comparação de aproximações A08](https://www.cs.cmu.edu/afs/cs/project/jair/pub/volume13/hauskrecht00a.pdf) · [DEC e históricos adaptativos A18](https://proceedings.mlr.press/v195/foster23b.html)

## Três buscas concentradas

### Decidir se vale a pena sondar

A classe candidata recebe uma sonda vetorial, ruído de translação, uma incerteza binária simétrica sobre o sinal e uma decisão quadrática terminal. Defina o ganho normalizado como a variância da média posterior de um rótulo em `{−1,1}`. Ele é exatamente `LC(P,Q) = (1/2) ∫ (p−q)²/(p+q)`. Esse funcional é a divergência de Le Cam, também relacionada à discriminação triangular, e sua raiz é métrica. Com Fisher de translação finita, a expansão local e a desigualdade triangular aplicada sobre n translações iguais dão, ao passar ao limite, `LC(f_{−z}, f_z) ≤ zᵀI_f z`. A perda do posterior é MMSE binária. A combinação dos ingredientes oferece um limiar operacional antigo em seus componentes. [Experimentos binários A04](https://jmlr.org/papers/v12/reid11a.html) · [Polyanskiy–Wu, §§7.1 e 7.11, A40](https://people.lids.mit.edu/yp/homepage/data/itbook-export.pdf)

Buscamos equivalências por projeto de sinais antipodais, baixas razões sinal-ruído, ruído não gaussiano, desenho de sensores binários, custo de potência, filtragem sob informação paga, discrepância triangular, distância de Le Cam e geometria de Fisher. A38 estuda derivadas de informação mútua em ruído geral. A39 otimiza erro de classificação com sinais potencialmente aleatórios. A43 fornece limiar para comprar continuamente informação de uma deriva oculta. A37 cobre MMSE gaussiana, e A52 cobre sinais fracos. Na seleção consultada não identificamos o mesmo enunciado matricial necessário e suficiente, nas mesmas hipóteses e com a mesma perda. O resultado pode ser um corolário conhecido com outra redação. Se `R` for apenas semidefinida, qualquer direção comum a `ker R` e `ker B` empata com zero, portanto a hipótese de unicidade deve excluir esse caso. [A37](https://doi.org/10.1109/TIT.2011.2111010) · [A38](https://doi.org/10.1109/ISIT.2005.1523430) · [A39](https://doi.org/10.1109/LCOMM.2010.02.091875) · [A43](https://arxiv.org/abs/2408.09693) · [A52](https://doi.org/10.1371/journal.pone.0034282)

### Número de inflexões do valor de informação

A não concavidade pode resultar da mudança de ação ótima ao comprar precisão. Radner e Stiglitz estudam a perda de rendimentos marginais decrescentes. Chade e Schlee examinam sob que hipóteses esse fenômeno se mantém. Keppo, Moscarini e Smith resolvem explicitamente o caso de duas ações e duas hipóteses com sinal gaussiano. Seu Teorema 3 prova uma inflexão para a priori fora da única quina. O caso da priori exatamente na quina é especial. [Radner–Stiglitz](https://pages.stern.nyu.edu/~rradner/publishedpapers/50Nonconcavity.pdf) · [Chade–Schlee](https://doi.org/10.1006/jeth.2001.2960) · [Keppo et al., A36](https://doi.org/10.1016/j.jet.2007.03.003)

Em 2002, Moscarini e Smith já consideraram explicitamente K ações não dominadas para dois estados, K−1 limiares na razão de verossimilhança e o valor como combinação das probabilidades de decisão. Eles estudam o grande tamanho amostral. [Seção 5A, A54](https://doi.org/10.1111/j.1468-0262.2002.00442.x)

Um envelope convexo linear por partes permite somar funções de quina com pesos positivos. A linearidade do valor esperado transporta essa decomposição para os valores e para as derivadas comparadas por precisão. Procuramos extensões multiação, curvas de demanda, somas de opções, valor esperado da informação amostral e modas de misturas de núcleos. A revisão não localizou um enunciado do tipo “pelo menos 2k−1 inflexões alcançáveis com k quinas” nessa classe. Se a campanha forneceu prova construtiva, trata-se de um aprimoramento delimitado e de prioridade em aberto. Alcançabilidade não fornece máximo nem determina a contagem para qualquer função de ganho. Uma transcrição comprovada de teorema de misturas tornaria a novidade apenas aplicacional.

### Potência do horizonte para o valor de uma amostra inicial

Para um sistema linearizado com grau relativo r, a primeira resposta impulsiva do canal de controle à saída tem forma `k τ^(r−1)/(r−1)!`. Sob desvio inicial quase constante e penalidade de energia `ρ>0`, a integração adjunta contra esse desvio produz `k(H−s)^r/r!` em primeira ordem. Seu quadrado integrado contém `k² H^(2r+1)/[(r!)²(2r+1)]`. Esse monômio e a constante específica para r=2 são exatamente uma entrada do Gramiano da cadeia de integradores. A fórmula anterior é explícita na equação (10) de Schober, Särkkä e Hennig. A hierarquia de potências de tempo curto é também conhecida para Gramianos de controlabilidade. [Schober et al., A41](https://doi.org/10.1007/s11222-017-9798-7) · [Schmerling, Janson e Pavone](https://stanford.edu/~pavone/papers/Schmerling.Janson.ea.ICRA15b.pdf) · [Trélat e Zuazua, A42](https://arxiv.org/abs/2609.37077)

A contribuição potencial é provar que o valor de um ensaio concreto no PG se decompõe em variância explicada pelo ensaio, sensibilidade física de atuação e essa potência, especificando políticas, custo, restrições e erro assintótico. A relação geral de LQG entre covariância e custo já é conhecida. A lei de curto horizonte não fornece uma porcentagem de desempenho recuperável no horizonte operacional. Se a política admite impulsos sem penalidade, custo terminal dominante, controle discretizado com período fixo, saturação ativa no equilíbrio ou outros atuadores com menor grau relativo, a dedução precisa ser refeita. Se a amplitude da incerteza multiplicar a própria sensibilidade da planta, a estatística pertinente pode ser uma média posterior da margem de primeira ordem, e não a média do desvio bruto. [Coprojeto LQG, A12](https://doi.org/10.1109/TAC.2020.2997661) · [Valor de um pacote, A20](https://doi.org/10.1109/TAC.2021.3113472)

## Limites da interpretação no processo químico

A dissertação confirma que PG é um caso genuíno de controle inferencial não linear, com filtros, sintonias e reguladores que podem ser reproduzidos. Pela mesma razão, o valor publicado de um índice para uma trajetória demonstra apenas o comportamento daquele desenho. A simplificação ao considerar apenas um canal manipulado e apenas uma função de custo precisa ficar visível ao lado de qualquer lei de potência. [Dissertação de Brandão, A44](https://dspace.sti.ufcg.edu.br/handle/riufcg/12684)

Os artigos de 2017 com coautoria de Walter sobre o etilbenzeno incluem composição nas colunas de destilação e seleção de variáveis secundárias de planta. Eles não contêm, por si, certificação do primeiro reator da monografia. O vínculo de valores de concentração a pureza final e a identificação térmica no reator exigem balanços e modelo auditados. [Composição nas colunas, A45](https://doi.org/10.5151/chemeng-cobeqic2017-202) · [Seleção de variáveis de planta](https://doi.org/10.5151/chemeng-cobeqic2017-223)

## Critério de publicação

Um artigo de controle de processos ganharia força com um par físico certificado, teste fora do conjunto de desenvolvimento, controle de unidades e um diagnóstico que antecipe o valor da próxima medição. Para um artigo de teoria de controle a principal pergunta é qual quantificador, classe de ruído, constante ótima, condição de saturação ou hipótese de informação traz algo além dos resultados acima. Os três problemas focalizados justificam registro matemático e revisão de prioridade adicional. Não fecham a questão de originalidade nem atestam desempenho industrial.

## Referências por assunto

- Teoria de decisão, informação binária e projeção. A01–A05, A40, A48.
- Controle ótimo parcialmente observado, relaxações e leis adaptativas. A06–A11, A18, A34, A35, A51.
- Inferência orientada à tarefa, LQG, aquisição e sinalização. A12–A17, A19–A21, A29, A36–A39, A43, A49, A52, A54.
- Observabilidade, restrições, geometria e estabilização. A23–A31, A41, A42, A47, A50.
- MPC, economia e engenharia de processos. A22, A32, A33, A44–A46, A53.
