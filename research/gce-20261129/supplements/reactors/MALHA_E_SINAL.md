# Sinal gaussiano fraco e resolução do comando

## Informação associada às trocas de ação

Considere um menu fixo finito, dois mundos equipados com uma priori \(0<\pi<1\), matriz de custos \(L_{ia}\) e sensor de médias gaussianas com mesma covariância positiva. Após branqueamento e projeção, \(Z\mid i\sim N((-1)^{1-i}d/2,1)\). A informação da observação é contínua. A origem ou dimensão dos estados que geraram as médias pode ser qualquer. A tabela de custos e o menu comum permanecem fixos na derivada em \(d\).

Seja \(F(p)=\min_a[(1-p)L_{0a}+pL_{1a}]\). Nos pontos de troca \(b_j\in(0,1)\), a inclinação de \(F\) cai de \(\lambda_j>0\). Declives iguais se combinam em um único trecho. Então \(F(p)=A+Bp-\sum_j\lambda_j(p-b_j)_+\). O valor da medição é \(V(d)=F(\pi)-E F(P)\), onde \(P=P(i=1\mid Z)\). A propriedade \(E[P]=\pi\) elimina os termos afins. Para \(l=\operatorname{logit}(b)-\operatorname{logit}(\pi)\),

\[
E[(P-b)_+]=\pi(1-b)\Phi(d/2-l/d)-(1-\pi)b\Phi(-d/2-l/d).
\]

Com efeito, \(P>b\) se e somente se \(d Z>l\). Tal expectativa é \(\pi(1-b)P_1(dZ>l)-(1-\pi)bP_0(dZ>l)\). As duas densidades, ponderadas pelos respectivos coeficientes, coincidem no limiar. A derivada entre as duas funções de partição reduz-se a

\[
V'(d)=\phi(d/2)\sqrt{\pi(1-\pi)}
\sum_j\lambda_j\sqrt{b_j(1-b_j)}
\exp\left[-\frac{(\operatorname{logit}b_j-\operatorname{logit}\pi)^2}{2d^2}\right].
\]

Em particular, uma quina na priori contribui \(\phi(0)\lambda_j\pi(1-\pi)d+o(d)\) a \(V\). Se a menor distância logarítmica às quinas é \(L>0\), defina \(C=\phi(0)\sqrt{\pi(1-\pi)}\sum_{j:|l_j|=L}\lambda_j\sqrt{b_j(1-b_j)}\). A integração de \(V'\), com \(V(0)=0\), produz \(V(d)\sim C d^3 e^{-L^2/(2d^2)}/L^2\). Isso segue por substituição \(z=L/s\) na integral de \(\exp[-L^2/(2s^2)]\) de zero a \(d\), seguida da assíntota da cauda normal. Se uma única ação minimiza para toda priori, a soma está vazia e \(V=0\).

**Antecedente direto.** A solução de valor do experimento gaussiano a dois estados e duas ações, e sua relação com uma opção, constam de Keppo, Moscarini & Smith (2008). Moscarini & Smith (2002, §5A) já tratam quinas de decisão com múltiplas ações. Reid & Williamson (2011) apresentam representações integrais do risco binário. Os cálculos acima aplicam essas construções às matrizes de custos dos reatores. A derivada foi conferida por revisão independente e recuperou os 15 ganhos numéricos das matrizes centrais com erro máximo \(1,96\times10^{-13}\). A interpretação de universalidade externa ou prioridade sobre as referências não se sustenta.

## Proposição de não comutação

Se \(\Theta\in\{-1,+1\}\) tem probabilidades \(1/2,1/2\), \(Y=\frac d2\Theta+Z,\ Z\sim N(0,1)\), perda \((u-\Theta)^2\) e ações em \([-1,1]\), defina \(V\) como a redução de risco esperada ao observar \(Y\). Para a grade uniforme \(G_\Delta=\Delta\mathbb Z\cap[-1,1]\) com \(1/\Delta\) inteiro e zero central, vale

\[
\lim_{\Delta\downarrow0}\lim_{d\downarrow0}\frac{V_\Delta(d)}{d^2}=0,\qquad
\lim_{d\downarrow0}\lim_{\Delta\downarrow0}\frac{V_\Delta(d)}{d^2}=\tfrac14 .
\]

**Prova.** A média posterior é \(m_d=\tanh(dY/2)\). Por decomposição condicional do erro quadrático, \(V_{\mathrm{cont}}(d)=E[m_d^2]\) e

\[
V_\Delta(d)=E[m_d^2-\operatorname{dist}(m_d,G_\Delta)^2].
\]

Para cada \(d>0,\ 0\le V_{\mathrm{cont}}(d)-V_\Delta(d)\le\Delta^2/4\). Na realização comum \(Y=Z+d\Theta/2\), tem-se \(m_d/d\to Z/2\) quase certamente e \(|m_d|/d\le |Z|/2+1/4\) para \(d\le 1\). Convergência dominada dá \(V_{\mathrm{cont}}(d)/d^2\to 1/4\). Para qualquer \(\Delta>0\) fixo, o ganho pontual é zero sempre que \(|m_d|<\Delta/2\). Seu módulo dividido por \(d^2\) está limitado por \((|Z|/2+1/4)^2\). Como \(m_d\to0\) quase certamente, o mesmo teorema dá \(V_\Delta(d)/d^2\to0\). Essa prova dispensa a expansão assintótica das caudas.

**Escala de transição.** Se \(d,\Delta\to0\) com \(d/\Delta\to\lambda\in(0,\infty)\), então

\[
\lim\frac{V_\Delta(d)}{d^2}
=E\left[\frac{Z^2}{4}-\frac{\operatorname{dist}(\lambda Z/2,\mathbb Z)^2}{\lambda^2}\right].
\]

A distância ao reticulado é contínua e limitada por \(1/2\). O suporte de \(m_d\subset[-1,1]\) e a inclusão dos extremos permitem substituir a grade finita pela distância ao reticulado completo. Aplicando a mesma realização acoplada e o mesmo majorante conclui-se a prova. O limite tende a zero quando \(\lambda\downarrow0\), pois para cada \(Z\) a ação central acaba sendo selecionada. Tende a \(1/4\) quando \(\lambda\to\infty\), com diferença no máximo \(1/(4\lambda^2)\). Trata-se de uma regra de dimensionamento da grade para este exemplo.

A projeção da média posterior em um menu discreto é clássica na estimação quadrática e quantização de fontes ruidosas. O interesse aqui está no controle da discretização de um estudo de desempenho e na separação da resolução do comando de uma limitação do sensor. A busca dirigida identificou antecedentes para as duas partes da prova. A prioridade da expressão de transição sob essa parametrização permanece inconclusiva.

## Verificação nos modelos de processo

Mantivemos o caso central, as mesmas trajetórias potenciais e a mesma lei térmica ao refinar o menu para 13, 25, 49, 97, 193 e 385 comandos. Variamos o parâmetro \(d\) de uma observação gaussiana hipotética. Isso permite avaliar o mesmo experimento decisório em outro nível de ruído ou sensibilidade química. As temperaturas da direção nula do PG continuam tendo separação zero. O desenho primário relata separadamente os \(d\) obtidos com cada sensor físico.

| Grade | PG, valor de um sinal com \(d=0,1\) | EB retirada fixa, valor de um sinal com \(d=0,005\) |
|---:|---:|---:|
| 13 | 0,0000000170 | \(5,01\times10^{-277}\) |
| 25 | 0,0000163 | \(1,04\times10^{-41}\) |
| 49 | 0,0000889 | \(9,09\times10^{-7}\) |
| 97 | 0,0001241 | \(1,00\times10^{-11}\) |
| 193 | 0,0001331 | \(1,05\times10^{-7}\) |
| 385 | 0,0001353 | \(6,89\times10^{-7}\) |

O valor da informação é a diferença de dois ótimos. A expansão aninhada do menu não aumenta nenhum dos dois custos absolutos, mas a diferença pode mudar em qualquer direção. No EB o alinhamento do ótimo sem observação com as células de decisão explica a inversão entre 49 e 97 comandos. As perdas extremas de representabilidade numérica aparecem como zero nos CSVs quando as caudas são muito pequenas. A caracterização das quinas permite distinguir isso de uma função de valor identicamente nula. Os 180 valores do estudo de sensibilidade e as quinas de todas as matrizes estão arquivados.

## Bibliografia

- Keppo, J., Moscarini, G., & Smith, L. (2008). The demand for information: More heat than light. *Journal of Economic Theory*, 138, 21–50. https://doi.org/10.1016/j.jet.2007.03.003
- Moscarini, G., & Smith, L. (2002). The law of large demand for information. *Econometrica*, 70, 2351–2366. https://doi.org/10.1111/j.1468-0262.2002.00442.x
- Reid, M. D., & Williamson, R. C. (2011). Information, divergence and risk for binary experiments. *Journal of Machine Learning Research*, 12, 731–817. https://www.jmlr.org/papers/v12/reid11a.html
- Wolf, J. K., & Ziv, J. (1970). Transmission of noisy information to a noisy receiver with minimum distortion. *IEEE Transactions on Information Theory*, 16, 406–411. https://doi.org/10.1109/TIT.1970.1054469
