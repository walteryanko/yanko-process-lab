# Ensaios de informação e decisão nos reatores PG e EB

## Pergunta e conclusão

Mantido o mesmo prazo de decisão, quanto custa escolher um comando a partir das temperaturas? O custo é identificável se a distribuição das condições iniciais, o objetivo físico, as medições admissíveis e o conjunto de comandos estiverem fixados. Neste ensaio a incerteza é uma composição inicial com duas possibilidades equiprováveis. A distribuição gaussiana das medições permite integrar o custo do melhor controlador que usa o histórico completo. O controlador oráculo recebe o índice do mundo e usa exatamente o mesmo conjunto de comandos. O resultado mede perda de desempenho operacional na tarefa simulada de um comando sustentado. Há uma obstrução térmica estrutural para uma direção do PG. No EB, o ensaio encontra direções de baixa separação térmica em janela finita.

| Cenário central com tela térmica comum | Ações 0 e 1 do oráculo, relativas à vazão nominal | Perda ótima com termometria | Com uma análise recente | Com uma análise colhida no início | Limite por sobreposição, termometria |
|---|---:|---:|---:|---:|---:|
| PG, modo invisível | 0,85417 e 1,14583 | 0,054632 | 0,009889 | 0,000427 | 0,054632 |
| PG, perturbação parcialmente visível | 0,72292 e 1,35000 | 0,0000000714 | 0,00000000257 | 0,00000000126 | 0,0000000458 |
| EB, tangente térmica, retirada fixa | 1,09000 e 0,91000 | 0,061449 | 0,031795 | 0,018893 | 0,061323 |
| EB, tangente térmica, retirada com gradiente | 1,09500 e 0,90500 | 0,060556 | 0,031335 | 0,018623 | 0,060479 |

Cada número de perda é a diferença entre dois custos esperados adimensionais. A análise de produto recupera 81,90% ou 99,22% da perda térmica ótima do PG invisível, conforme seja recente ou inicial. No EB de retirada fixa as frações são 48,26% e 69,25%. Os números valem para a janela, as exatidões e a priori deste caso. Uma análise já colhida só entra na comparação quando o resultado está disponível no prazo comum. O caso físico de interesse envolve a competição entre lavagem da perturbação inicial e inovações químicas posteriores.

## Equações e unidades físicas

No PG, \(x=(C_A,C_B,C_C,C_M,T,T_j)\). As concentrações têm unidade kmol/m³, os tempos h e as temperaturas K. A vazão molar de água de resfriamento \(m_w\) tem unidade kmol/h, confirmada pela dissertação, pp. 39–40. A entrada manipulada nominal é 453,59237 kmol/h. O equilíbrio calculado é \((0,607025,33,989102,2,295765,3,628487,332,333618,314,397585)\). O port do modelo MATLAB preserva a conversão histórica de \(T_{\rm F}+460\), o balanço térmico de \(C_p\) constante e a cinética \(r=k(T)C_A\). O experimento usa somente esse modelo M0. O SHA-256 do arquivo MATLAB original recuperado do Drive e do blob histórico é idêntico, d7b785681794850a4b78c2b8cfab2151f71b35b4d389efbf77383ecd8c10d086.

No EB, \(x=(C_E,C_B,C_{EB},C_{DEB},T)\). O produto avaliado é a fração molar \(C_{EB}/\sum_{i=1}^4 C_i\) no **primeiro reator**. As concentrações estão em kmol/m³, \(T\) em °C, a vazão \(f_E\) em m³/h, a retirada de calor em kcal/h. As três reações incluem formação de EB, alquilação secundária e transalquilação. A reconstrução do TFC fornece equilíbrio \((0,0358945,4,630172,1,969910,0,371690,160,876134)\), \(f_{E0}=82,59918\) m³/h e fração molar 0,281108. O duty efetivo de 21.718.244 kcal/h, aproximadamente 25,24 MW, foi ajustado ao equilíbrio do modelo reduzido. A densidade e as capacidades fixas são as da reconstrução. A diferença para o flowsheet Aspen e para o duty de Luyben impede inferência econômica industrial diretamente a partir dessas equações.

A segunda lei de retirada do EB, já usada na campanha de novembro, é \(Q(T)=Q_0\max[0,(T-140{,}85)/(160{,}876134-140{,}85)]\). A campanha usa os mesmos dois modelos de retirada e o mesmo kernel arquivado. A lei é conhecida dentro de cada comparação. A dúvida entre leis pertence a outra questão de identificação. O conjunto térmico comum exclui qualquer comando que exceda 344,2611 K no PG ou 165 °C no EB em qualquer dos dois mundos nos pontos de monitoramento. O limite do EB é hipótese de pesquisa. A verificação oferece resolução de oito subdivisões por amostra e sua natureza é numérica. No cenário central tangente do EB, passam 45 dos 49 comandos com retirada fixa e 49 com gradiente. O maior pico nas trajetórias do conjunto sem tela chega a 166,0092 °C sob retirada fixa.

## Construção do experimento pareado

A priori é conhecida tanto pelos candidatos quanto pelo referencial e se concentra em dois estados iniciais. No PG, a direção invisível é \(v=(0,-c_{p,C}/c_{p,B},1,0,0,0)\), com razão \(46/18\). A contraprova parcialmente observável usa \(v=(1/4,0,1,0,0,0)\). No EB, uma direção troca EB e DEB mantendo concentração total. A outra perturba \(C_B,C_{EB},C_{DEB}\), fixa \(v_E=0,v_{EB}=1\) e resolve \(\sum v_i=0,\ \nabla_C\dot T\cdot v=0\) no equilíbrio. Obtêm-se aproximadamente \(v_B=-0,55355,\ v_{DEB}=-0,44645\). Com os dois estados simétricos a cinética polinomial de grau dois em composição cancela exatamente a parte par da diferença de taxas de calor no instante inicial. Derivadas de ordem superior podem distinguir as trajetórias.

Os estados são \(x_{\pm}=x_{\rm ref}\pm\delta v\). No cenário central \(\delta\) vale 0,28 kmol/m³ no PG e 0,105 kmol/m³ no EB. A ação nominal é mantida por seis amostras. As amostragens são 0,015 h e 0,025 h. Mede-se \(T,T_j\) no PG com desvios padrão 0,76944 e 0,59 K e \(T\) no EB com 1,5 °C. A análise adicional tem desvio padrão de 0,10 kmol/m³ de PG ou 0,012 em fração molar de EB. Os erros de medidas são normais independentes. Entradas e parâmetros são conhecidos em cada caso. O ensaio primário não introduz ruído de processo.

A ação terminal é uma fração \(a\) da vazão nominal aplicada por 14 amostras. \(a\in[0,65,1,35]\) no PG e \(a\in[0,88,1,12]\) no EB, inicialmente em 49 níveis equidistantes. Define-se

\[
L_\theta(a)=\frac{1}{14}\sum_{j=1}^{14}\left(\frac{z_j(\theta,a)-r}{s_z}\right)^2+
0{,}025\left(\frac{a-1}{a_{\max}-1}\right)^2 .
\]

Termos de energia ou consuntivos financeiros requereriam trabalho termodinâmico e preço definidos. O segundo termo mede esforço de atuação normalizado. O acervo também fornece IAE, ISE, ITAE em unidades físicas e h, erro de ação relativo, probabilidade de comando nas extremidades da grade, tempo de execução, mínimo das concentrações, máximo térmico e integral de excesso térmico. O RMSE de cada estado e sua normalização correspondem ao instante da decisão. As trajetórias preservam estados durante toda a janela. A função de custo é própria do protocolo. A IAE histórica de novembro e a pureza do produto após a separação têm definições diferentes.

## Geometria do dado e do custo

Para prefixo fixo, \(Y\mid \theta=i\sim N(\mu_i,\Sigma)\) e \(d^2=(\mu_1-\mu_0)^T\Sigma^{-1}(\mu_1-\mu_0)\). A soma inclui todos os canais, instantes e, quando autorizada no desenho, a análise química. A razão de verossimilhanças logarítmica \(\ell\) tem distribuição \(N((-1)^{1-i}d^2/2,d^2)\). A priori equiprovável dá \(p(Y)=\mathrm{logit}^{-1}(\ell)\). A função \(F(p)=\min_a[(1-p)L_0(a)+pL_1(a)]\) é a envoltória inferior de retas. Em cada célula de \(p\) a ação ótima é fixa. Integrar as probabilidades dessas células sob cada mundo fornece \(J_B=E F(p(Y))\). O oráculo custa \(J_O=(\min L_0+\min L_1)/2\). Randomização adicional não reduz o mínimo de uma expectativa linear. A globalidade do ótimo se refere a **todas as regras de decisão para essa grade terminal e esse prefixo**.

O limite por sobreposição é

\[
J_B-J_O\ \ge\ 2\Phi(-d/2)[F(1/2)-J_O].
\]

Com \(g_i(a)=L_i(a)-\min L_i\ge0\), decomponha as densidades em uma parte comum \(\min(f_0,f_1)\) e excessos positivos. Na parte comum, para cada observação, \((g_0(a)+g_1(a))/2\ge F(1/2)-J_O\). A integral da parte comum é \(2\Phi(-d/2)\). Quando \(d=0\), toda a massa é comum e a desigualdade é igualdade. Esse argumento sob condições binárias é uma aplicação da teoria de decisão.

No cenário central do PG, a regra MAP escolhe o ótimo de um dos mundos. Ao usar apenas temperaturas e desempate aleatório, seu custo esperado é 0,239896. O ótimo térmico custa 0,182258 e o oráculo 0,127626. Substituir MAP por decisão de risco mínimo recupera 51,34% da distância de MAP ao oráculo. A ação nominal já alcança o ótimo térmico nesse caso. No EB tangente de retirada fixa, os respectivos custos são 0,202215, 0,139514 e 0,078066. Uma troca de MAP pelo ótimo recupera 50,50% do gap de MAP, enquanto trocar a ação nominal pelo ótimo recupera somente 0,00166% do gap da ação nominal. A margem para aprimoramento algorítmico depende do comparador.

## Teorema de transporte da amostra de PG

**Hipóteses.** No M0, as capacidades molares são constantes e o prefixo de entradas é comum e conhecido. Considere uma fibra de estados iniciais \(x_0+zv\) em domínio de existência com concentrações positivas. Ao longo desse prefixo as diferenças são \(\Delta C_A=\Delta C_M=\Delta T=\Delta T_j=0,\ \Delta C_C(s)=g(s)\Delta C_C(0),\ \Delta C_B(s)=-(c_{p,C}/c_{p,B})\Delta C_C(s)\), com \(g(s)=\exp[-\int_0^s D(r)\,dr]\) e \(D=F_{\rm volumétrico}/V>0\).

**Prova.** A taxa de reação \(k(T)C_A\), os termos de alimentação, o calor trocado e a capacidade total são idênticos sobre a fibra, pois \(c_{p,B}\Delta C_B+c_{p,C}\Delta C_C=0\). Os balanços de massa das diferenças se reduzem a \(\dot{\Delta C_i}=-D\Delta C_i\) para \(i=B,C\). A proposta satisfaz as equações, e unicidade local conclui a identidade até o fim do domínio. Uma política causal que só vê termometria pode ser acoplada nos dois mundos usando as mesmas realizações de sensores e aleatorização interna. O prefixo de ações coincide no acoplamento. A simetria de PG já estava documentada nas campanhas de 20/10 e 26/11.

Considere as duas possíveis coletas de produto em \(s<t\), com ruído independente \(N(0,r)\) de mesma variância absoluta, e entrega dos resultados até a mesma decisão terminal. Seja \(a=\exp[-\int_s^t D(r)\,dr]\). Se \(m_s,m_t\) são os centros das trajetórias com esse mesmo prefixo, transforme a medição precoce em

\[
\widetilde Y_t=m_t+a(Y_s-m_s)+\epsilon,\qquad \epsilon\sim N(0,r(1-a^2)).
\]

Em cada estado da fibra a média de \(\widetilde Y_t\) é a concentração em \(t\) e a variância é \(r\). A transformação independe do verdadeiro \(z\). Portanto a coleta precoce domina a tardia na ordem de Blackwell para todos os funcionais de decisão sobre a fibra sob as hipóteses. Uma química antiga pode ser combinada com o mesmo histórico térmico independente de \(z\) sob esse prefixo. A conclusão expressa dominância fraca e admite igualdade na tarefa. Se o valor da retirada, as incertezas de fundo ou o prazo de disponibilidade mudam, é preciso reavaliar os dois experimentos.

**Quando inovações posteriores invertem a escolha.** No auxiliar escalar gaussiano \(Z_s\sim N(0,p),\, Z_t=a Z_s+\eta,\ \eta\sim N(0,q)\) independente, com ruído de medição \(N(0,r)\), tem-se \(P=a^2p+q\). A redução de variância terminal por uma medida precoce é \(b=a^2 p^2/(p+r)\). Para medida recente, ela é \(P^2/(P+r)\), função estritamente crescente de \(P>0\). A igualdade ocorre em

\[
q_*=\frac{b+\sqrt{b^2+4br}}{2}-a^2p .
\]

Com \(0<a<1,\ p,r>0\), o primeiro ganho é maior em \(q=0\), logo \(q_*>0\). A coleta precoce tem menor variância posterior se e somente se \(q<q_*\). Cada experimento gaussiano escalar, condicionado em \(Z_t\), equivale por reescala a \(Z_t\) mais ruído independente. Assim, a menor variância posterior nesse prior conjunto também dá o mesmo ordenamento de Blackwell para o alvo \(Z_t\). A unidade de \(q\) é concentração ao quadrado por intervalo. Ela representa a variância acumulada. No central, \(a=0,5517253,\ p=0,0784,\ r=0,01,\ q_*=0,00470784\). O desvio padrão limiar é 0,06861 kmol/m³. A extensão é gaussiana escalar, com distribuição diferente do experimento binário dos reatores. A campanha não mediu esse \(q\) em planta. Controle estocástico e otimização de amostragem já têm tratamento em Kushner, Athans e Tanaka & Okita.

## Contraexemplos e validação

No caso PG com pequeno desvio de alimentação e referência positiva, os dois históricos térmicos são exatamente idênticos, o RMSE de \(C_C\) na decisão é 0,05485 kmol/m³ e ambos os oráculos escolhem \(1,35 m_{w0}\). O custo de informação de controle é exatamente zero na grade nessa tarefa. A incerteza de composição por si só não determina a utilidade de um analisador. O par visível central com \(d=10,438\) mostra a situação oposta, na qual a termometria praticamente recupera a ação do oráculo. O EB tangente tem \(d=0,005166\) sob retirada fixa e \(d=0,003199\) sob gradiente. A barreira observada nesses ensaios é de separação finita e ruído, com \(d>0\).

O protocolo principal contém seis combinações de reator, lei térmica e direção. Em cada uma foram executados um piloto e oito casos reservados. As 54 configurações geraram 5.292 custos individuais na grade e 1.080 riscos exatos sob as combinações de desenhos, grades e telas. Entre os 48 casos reservados, a coleta inicial reduziu conjuntamente o custo de decisão e o RMSE da variável-alvo em 44 casos frente a termometria. Ao comparar as duas datas de coleta, o custo da inicial ficou menor em 38, houve dez empates à tolerância absoluta \(10^{-10}\), e a recente ficou menor em zero. Estes números descrevem o conjunto fixo e contam cenários de mesmo modelo e de perturbações relacionadas. Os casos controlados com \(q>q_*\) explicam como a ordenação pode inverter.

A validação secundária cruzou seis métodos, três desenhos e 18 coortes, cada qual com 8.192 amostras independentes de ruído por mundo e ruído pareado entre métodos. Os comparadores EKF e UKF filtram a coordenada de incerteza inicial escalar. O MHE em janela completa usa custo de chegada gaussiano, os dados físicos ao longo da janela e 257 valores admissíveis. Todos aplicam o mesmo controlador de escolha de comando finito pelo estado estimado. MAP binário, Bayes binário e melhor ação sem observação completam o conjunto. A informação disponível é comum e as aproximações dos momentos/perda podem diferir. A comparação tem dimensão menor que os estimadores de estado completo da dissertação. No central PG invisível, EKF/UKF/MHE atingiram o ótimo térmico. Com uma química recente os excessos de custo sobre Bayes foram aproximadamente 0,00422, 0,00422 e 0,00420. No EB tangente de retirada fixa foram aproximadamente 0,00137 para os três. A incerteza de Monte Carlo consta em observer_comparison.csv com intervalos normais pareados e limites não assintóticos de Hoeffding. Eventos raros podem escapar às 8.192 réplicas e reduzir artificialmente o erro padrão empírico. O risco exato substitui Monte Carlo sempre que disponível.

A integração DOP853 foi confrontada com Radau independente nos dois mundos em todas as 54 configurações. O maior resíduo por componente nas unidades nativas foi \(1,52\times10^{-8}\). A reprodução das duas leis do EB pelo kernel C original de novembro, RK4 com 32 subpassos, diferiu em até \(9,60\times10^{-9}\). Sessenta integrais de mistura gaussianas independentes da rotina de células coincidiram com o risco a \(6,66\times10^{-16}\). O maior efeito observado da troca de 25 para 49 comandos sobre o gap foi \(4,87\times10^{-4}\). A integração computacional das ODEs e a tela térmica têm erro numérico. O cálculo do ótimo decisório no menu finito possui prova analítica.

## Limitações e teste decisivo

O oráculo conhece apenas o mundo inicial e atua dentro do mesmo menu térmico comum. No benchmark a primeira ação é pré-fixada. A segunda é sustentada e não há oportunidades intermediárias de reotimização. Alimentações conhecidas, sensores sem viés, duas condições iniciais, custos quadráticos, parâmetros conhecidos, cinética uniforme e ausência de ruído de processo tornam a identificação da perda causalmente interpretável na simulação. Muitos controles de planta estão fora da classe, inclusive MPC original com replanejamento contínuo. Esses resultados não fornecem uma fração da perda de controle recuperável para um episódio de novembro ou para qualquer reator industrial arbitrário. A mesma cautela vale para conclusões sobre gasto energético ou malhas com remoção de calor incerta.

O anexo `inventory_appendix/README.md` examina a objeção física de que o histórico da carga já informa inventários. Na direção estequiométrica e com inventários idênticos, o gap térmico central do PG foi $9,57\times10^{-94}$, enquanto no EB com metade da extensão de transalquilação o gap permaneceu 0,059533 para retirada fixa e 0,058661 para retirada com gradiente.

O experimento prioritário é estimar de modo independente \(q\), a variância e o atraso reais do analisador e a incerteza da trajetória de referência. Depois, testar uma política com duas ou mais coletas possíveis e replanejamento, mantendo o mesmo orçamento, atuação e custo para todos os métodos. No EB, tratar a lei de remoção de calor como variável latente e testar a deconvolução de erro de modelo e erro de composição. Se a resolução de ação for numérica, confrontar seu resultado com ações contínuas e estudo por refinamento antes de chamar de física a diferença em orçamento de informação.

## Referências primárias

- Brandão, W. Y. A. (2019). *Uso de observadores de estado aplicados no controle inferencial preditivo de processos não lineares*. Dissertação de mestrado, UFCG. https://dspace.sti.ufcg.edu.br/handle/riufcg/12684
- Brandão, W. Y. A. (2016). *Uso de sensores virtuais como observadores de estado aplicados na dinâmica e controle de processos químicos lineares e não lineares*. TFC, UFPB. Capa e texto primários recuperados no acervo do autor.
- Luyben, W. L. (2011). Design and control of the ethyl benzene process. *AIChE Journal*, 57, 655–670. https://doi.org/10.1002/aic.12289
- Kushner, H. J. (1964). On the optimum timing of observations for linear control systems with unknown initial state. *IEEE Transactions on Automatic Control*, 9, 144–150. https://doi.org/10.1109/TAC.1964.1105663
- Athans, M. (1972). On the determination of optimal costly measurement strategies for linear stochastic systems. *Automatica*, 8, 397–412. https://doi.org/10.1016/0005-1098(72)90099-4
- Tanaka, S., & Okita, T. (1985). Optimal timing of observations for state estimation in a one-dimensional linear continuous system. *Automatica*, 21, 329–331. https://doi.org/10.1016/0005-1098(85)90067-6
- Keppo, J., Moscarini, G., & Smith, L. (2008). The demand for information: More heat than light. *Journal of Economic Theory*, 138, 21–50. https://doi.org/10.1016/j.jet.2007.03.003
