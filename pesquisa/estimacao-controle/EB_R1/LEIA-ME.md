# R1 de etilbenzeno • campanha pareada de 26/11/2026

A simulação acompanha a fração molar de EB na saída de R1, com T1 como única medição de estado. A única entrada manipulada é a válvula de etileno. O horizonte dura 10 h, com 400 amostras de 90 s. As vazões, o dever térmico e as temperaturas de alimentação efetivamente realizados diferem dos comandos conhecidos pelo observador. A verdade inclui ruídos independentes de 1% e 0,2 °C, respectivamente, e T1 tem ruído de 1,5 °C. O filtro usa os mesmos comandos que o controlador e observa a amostra de T no final de cada intervalo.

## Fontes e implementação

A fonte das cinco EDOs é [ProcessLab, modelo do R1](https://github.com/walteryanko/yanko-process-lab/blob/research/ethylbenzene-combinations/research/ethylbenzene/model.py), blob Git 6d89b117d25ea4c6c663f283f1733a5b1a38e6a4. As três reações e os parâmetros térmicos são mantidos. A licença MIT acompanha o modelo. A segunda lei térmica usa Q(T) = Q₀ máx[0, (T−140,85)/(Tnom−140,85)], descrita no [relatório de novembro](https://drive.google.com/file/d/1ciQoXP_Zt9KPPeVKPC54AsdZs1DwGKA4/view). O código C novo foi comparado com o RHS Python e integração independente DOP853 em quatro condições de um passo com erro absoluto abaixo de 2×10⁻⁶. Na campanha executada, a integração da planta usa 16 subpassos RK4 e a predição usa 8. O PI de comparação usa o ganho recuperado da sintonia por relé, integral com anti-windup e limites iguais (4–200% da vazão nominal e variação máxima de 12% da nominal por amostra).

O banco contém um FKE por lei térmica. A verossimilhança de T determina os pesos das hipóteses, com probabilidade de transição de 0,005 por amostra. No estimador de posto 2, G inclui o efeito de sete erros independentes de entrada sobre o estado após um passo. Reescalamos pelo XS do modelo, preservamos as duas maiores direções singulares, restauramos unidades e adicionamos G₂G₂ᵀ à covariância diagonal de base. A correção das concentrações é projetada para preservar os inventários de anéis aromáticos e de equivalentes de etileno, e cresce com a renovação do volume do reator. Não se trunca o vetor de estados. Os FKE “fixo” e “informado” usam Q diagonal multiplicada por 64; o banco “projetado” também. As variantes de matriz de entradas “posto2” e “completo” usam a diagonal original mais a contribuição das entradas.

O controlador avalia nove comandos de vazão de etileno (incrementos de −12%, −8%, −4%, −2%, 0, +2%, +4%, +8%, +12% da vazão nominal, sujeitos aos limites). Em cada lei térmica e comando, prediz 16 passos mantendo a vazão proposta, calculando erro quadrático acumulado e penalização do incremento de válvula. A estratégia “media_acoes” implementa a média das duas ações ótimas ponderadas por probabilidade. “regret” age por argmin sobre os nove comandos do máximo por lei de p_m[J_m(a)−min_b J_m(b)]. Os dois controles usam o mesmo horizonte e a mesma informação. O método usa multiplicações clássicas e decomposição singular. A versão de posto completo serve de ablação para o posto 2.

Na triagem, foram executados sete pares em 2 leis, 4 condições e 12 sementes. A expansão adicionou quatro pares em todas essas condições e o PI de modelo correto somente na planta gradiente, pois este coincide com a referência fixa na outra planta. Isso totaliza 672 + 432 = 1.104 episódios de desenvolvimento, com a mesma semente por método. O primeiro ensaio de fumaça de 56 episódios é um subconjunto exato da triagem e não entra na contagem.

Após a triagem, congelou-se o híbrido “regime”: usa PI habitualmente e muda para “regret” quando o comando de vazão de reciclo fica abaixo de 75% da nominal. A regra usa a vazão de reciclo comandada atualmente disponível. O objetivo primário prévio da confirmação é o ganho de IAE e RMSE sob os dois degraus da monografia nas duas leis térmicas. Em teste mantivemos o novo estimador de posto 2, confrontamos o híbrido com os dois controladores que o compõem e com um PI + FKE informado da verdadeira lei térmica. O teste usa 24 novas sementes, dois modelos de planta e seis cenários, totalizando 1.152 episódios. Os degraus regulatórios ocorrem em 5 h; além de nominal e estresse cinético, incluíram-se cortes de reciclo de 20% e 35% para sondar o limiar escolhido. O estresse usa k₁×1,25, k₂×0,9, k₃×1,1, ruído de entradas triplicado e T ausente em 5,5–6 h. As sementes são independentes do desenvolvimento.

Todos os episódios registram IAE em fração molar·h, RMSE em fração molar e movimento total da vazão de etileno normalizada; também há IAE e RMSE após 5 h. Observam-se extremos térmicos na grade de amostragem. A guarda numérica verifica 0–220 °C no final de cada passo, sem restrição de segurança térmica na otimização. A falha de qualquer episódio torna o resultado incompleto na tabela e é registrada. As porcentagens tomam a razão entre médias de episódios pareados. O resumo da confirmação usa 10.000 reamostragens pareadas comuns das 24 sementes. Os intervalos caracterizam as perturbações de simulação especificadas. O relatório anterior simulou um H16 diferente; estes novos arquivos não o reimplementam. Pureza após destilação e segurança industrial não foram validadas.

## Reprodução

Python 3.11+ com numpy, scipy e pandas. O compilador C deve estar disponível como cc. Dos dois arquivos históricos CSV é possível refazer a reanálise sem acesso ao Drive. Para extrair os mesmos dados do XLSX original, baixe a [planilha](https://drive.google.com/file/d/1STG-7q1reUm0HRGdkfWMFZ2vQ_EDWg0a/view), salve como comparacoes.xlsx e instale openpyxl.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 EB_WORKERS=4
python campaign.py
python campaign.py --extra
python analyze.py
python campaign.py --confirm
python confirm_analysis.py
python reanalyze_history.py
```

A primeira confirmação reduziu ambos os erros médios em três dos quatro regulatórios, mas o IAE do gradiente/reciclo subiu 0,044%. Essa confirmação foi mantida e, para a rodada seguinte, integrou o desenvolvimento. Uma segunda versão usa a verossimilhança da temperatura para selecionar o modo de operação: predição por arrependimento só se o reciclo é baixo E a probabilidade de Q constante supera 50%, pois é o ramo constante que perde estabilidade no corte documentado. O retorno da predição ao PI reconstitui a integral a partir do comando aplicado para evitar um salto. Os limiares foram definidos antes de usar outras 24 sementes, de 3987715 a 3987738. Essa confirmação final (864 episódios) compara a regra nova, a primeira regra e o PI+FKE informado, sempre em seis cenários × duas leis. Para reproduzir a última etapa, execute:

```sh
python campaign.py --final
python confirm_analysis.py --final
```

Nesta análise exploratória iterativa, apenas essas 24 sementes da terceira rodada constituem a confirmação independente da regra final. O mecanismo e sua evidência prévia são do ProcessLab; a ideia nova foi fazer a seleção depender simultaneamente da alimentação atual e da probabilidade causal do modelo, mantendo uma matriz de perdas de oportunidade. A menor dimensão do fator de covariância é avaliada por ablação, sem alegar vantagem de velocidade para a decomposição SVD. Uma representação reduzida da incerteza continua precisando do modelo completo de cinco estados e três reações.

Os programas recompilam o núcleo C antes de simular. episodes.csv e extra.csv contêm a triagem, confirm.csv contém a confirmação. summary.csv e confirmation_summary.csv trazem resultados por célula e incertezas. confirmation_minimax.csv conserva o teste conjunto nas oito razões regulatórias da janela completa. historical_means.csv e historical_decision.csv contêm médias e sensibilidade ao peso de IAE da campanha de 22/11. Uma cópia da planilha proprietária original não é necessária à reprodução.

final.csv contém os 864 episódios finais. As tabelas final_summary.csv e final_minimax.csv usam exclusivamente essas novas sementes. Os ICs por célula são descritivos (percentil do bootstrap); o máximo sobre as oito razões primárias também recebe seu próprio bootstrap pareado.

## Resultado da última confirmação

Nos degraus regulatórios, a maior entre as oito razões (média do erro no candidato dividida pela média no PI informado para a mesma condição, tanto para IAE quanto RMSE) foi 0,9919253, IC bootstrap pareado de 95% para o máximo [0,9890306; 0,9948533]. No corte de 50% do reciclo com Q constante, o ganho médio após 5 h foi de 97,045% no IAE e 12,613% no RMSE (IC do segundo ganho [3,785%; 20,467%]). A temperatura mínima média chegou a 106,01 °C; isso evidencia a limitação de retirar calor constante mesmo abaixo do meio refrigerante de 140,85 °C. Com Q por gradiente e o mesmo corte, Tmin média ficou em 154,48 °C. No degrau de benzeno com Q constante, Tmax média chegou a 182,27 °C. Na condição de estresse cinético com Q constante, o RMSE cresceu 0,271% (IC de 95% para o aumento [0,064%; 0,479%]). Aplicação industrial, pureza a jusante e superioridade ao H16 sob as mesmas sementes permanecem questões abertas.

Na ablação sobre os oito casos de desenvolvimento com predição por arrependimento, posto 2 e fator completo diferiram em no máximo 0,018% na média de IAE e 0,00062% na média de RMSE, medidos relativamente ao fator completo. A evidência sustenta a semelhança neste recorte, sem medir aceleração ou demonstrar que a compressão causou o ganho. Na reanálise histórica com pesos iguais entre os quatro regulatórios, o custo w IAE/IAE_PI + (1−w) RMSE/RMSE_PI iguala H16 e NMPC40 em w=0,13372. Esse cruzamento depende do conjunto de cenários, da referência informada correspondente a cada planta e de ignorar a diferença de custo de CPU.
