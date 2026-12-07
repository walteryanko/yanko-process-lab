# Neutralização ácido–base com tampão não medido

Fonte primária: S. K. Sharma, S. F. McLoone e G. W. Irwin (2005), *Genetic algorithms for local controller network construction*, DOI 10.1049/ip-cta:20045110. [PDF dos autores](https://mural.maynoothuniversity.ie/id/eprint/686/1/IEEPD_Sanjay_McLoone_01515985_2005.pdf).

## Modelo e observação

Três correntes bem misturadas (ácido q1, tampão q2 e base manipulada q3, mL/s) alimentam o tanque de área 207 cm², com vazão de saída 8,75√h. A altura satisfaz dh/dt = (Σq − 8,75√h)/207. Para cada invariante W em {Wa,Wb}, dW/dt = Σqi(Wi−W)/(207 h). Em mmol/L, os invariantes de entrada são Wa=(3; −30; −3,05) e Wb=(0; 30; 0,05). O equilíbrio de eletroneutralidade resolve Wa + 1000(10^(pH−14)−10^(−pH)) + Wb(1+2·10^(pH−10,25))/(1+10^(6,35−pH)+10^(pH−10,25))=0. O simulador usa RK4 a cada 15 s e bisseção para pH. A medida chega com 30 s de atraso. A temperatura e as constantes de equilíbrio são fixas.

Com (q1,q2,q3)=(16,6; 0,55; 15,6), a simulação reproduz altura 14,00898 e pH 7,02579 (fonte arredondada 14,0 e 7,0). As integrações de degrau e as raízes encontram-se nos CSV nominais. Reconstruímos a agenda da figura 21 com 19 níveis de referência, 50 min por nível. A fonte fornece curva, sem tabular IAE ou RMSE de Wb. O extrator opcional verifica o hash do PDF antes de digitalizar. A largura e o arredondamento das curvas limitam a precisão de comparação gráfica. Os arquivos source_plateaux.csv e source_comparison.csv fornecem os valores usados, com horário 47,5 min após cada degrau. No caso sem ruído, IAE reconstruído = 124,596 pH·min para a referência e 56,346 pH·min para o par selecionado. Ambos usam os limites de vazão da campanha.

## Pesquisa e validação

Nos episódios ordinários a vazão de tampão é desconhecida. São 160 decisões por episódio de 40 min. O tampão começa em 0,55 mL/s e em três instantes recebe valores independentes uniformes em [0,16; 1,04]. Quatro degraus de referência passam por regiões acima e abaixo do neutro e o pH recebe ruído normal independente σ=0,035. O código especifica cada instante e faixa. Limites de q3 são 9 e 22 mL/s. A referência usa preditor com alimentação nominal e PIDs locais das equações 13–15 da fonte. Usamos Gaussianas normalizadas pela soma, com os valores publicados como larguras; a leitura alternativa como variâncias foi testada em sensitivity.csv.

A grade inicial cruzou preditor fixo e banco de 21 modelos com PIDs locais, PI incremental fixo e inversão da condição estacionária acrescida de PI incremental. O banco cobre q2 de 0,10 a 1,10 em passos de 0,05. Os preditores recebem ações idênticas. A discrepância do pH observa o atraso correto nos históricos. Os pesos exponenciais usam erros quadráticos com memória decrescente e uma escala de 0,055 pH. A estimativa de Wb é média ponderada dos estados no instante corrente. O q2 médio alimenta a inversão. Os pesos são uma heurística de rastreamento em banco de modelos com hipótese constante e memória, sem pretensão de representar o posterior exato de uma vazão que muda.

Usamos 12 perfis no desenvolvimento; triagem e refinamento compartilharam esses 12 perfis. O vencedor inicial ativou os refinamentos da memória (3, 6 e 12 amostras) e do ganho proporcional da inversão (0,25, 0,50, 0,85). O conjunto final incluiu 20 pares e 40 perfis independentes de teste. O escore minimiza a maior de duas razões de médias e desempata pela soma. O arquivo selection.json é salvo antes da execução do teste. O vencedor bank3+inv085 reduziu o RMSE médio de Wb de 0,186955 a 0,052329 mmol/L e IAE de pH de 12,944527 para 7,014777 pH·min. As 39 vitórias duplas em 40 perfis referem-se à família nominal de incerteza. O tempo amortizado no lote vetorizado foi 0,0243 e 0,0416 ms por passo e perfil para referência e candidato (inclui planta e instrumento). Esse tempo difere da latência de uma execução escalar.

Quando a vazão ácida também sofreu saltos independentes uniformes de ±1,8 mL/s sobre o nominal, o RMSE médio aumentou 67,38%, apesar de redução de 43,86% no IAE. O estresse reutiliza os 40 perfis originais e acrescenta novas perturbações comuns. O banco atribui a discrepância a um único mecanismo. O experimento mede a perda de robustez dessa hipótese.

## Reprodução

Execute, nesta pasta ou a partir de seu caminho, campaign.py, depois stress.py e source_closed_loop.py. O extrator figure_source.py requer PyMuPDF e o PDF original apenas se quiser reconstruir os dados gráficos. Exemplo: python figure_source.py caminho/do/artigo.pdf. Os arquivos CSV necessários às outras etapas já acompanham o pacote.
