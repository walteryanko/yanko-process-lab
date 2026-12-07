# Revisão documental e verificação independente

## Continuidade com os dois estudos do ProcessLab

Os relatórios de 22 de novembro de 2026 foram lidos integralmente. Os números deste quadro pertencem àquela campanha. Os quatro reatores abertos constituem as novas execuções.

| Fonte autoral | O que foi medido | Consequência para esta pesquisa |
|---|---|---|
| [PG, pp. 1, 3, 5–7](https://drive.google.com/file/d/17BE2pHb_r2nUIAswQ-RiOMTgxOSQ9Eui/view) | EKF com inventários e calor aparente, inversão da dinâmica da concentração e supervisão térmica. Frente a UKF-RK4 com NMPC reescalado, os dois erros caíram em 576/576 pares. As medianas das variações pareadas de IAE e RMSE foram −32,9% e −49,9%. Quando o NMPC recebeu o mesmo observador e calor estimado, as vitórias duplas caíram a 160/576. | Comparar o ganho marginal ao dar o mesmo modelo aos dois controladores. Medir o movimento do atuador junto aos erros. |
| [EB, pp. 1–3, 5–6](https://drive.google.com/file/d/1ciQoXP_Zt9KPPeVKPC54AsdZs1DwGKA4/view) | Dois FKE classificaram hipóteses de resfriamento e ponderaram o controle. No corte de reciclo com calor constante, os ganhos médios de IAE e RMSE em 0–10 h chegaram a 94,27% e 0,235% frente a PI + FKE fixo. Os dois erros caíram em 28 de 48 sementes. Pós-distúrbio (5–10 h), o RMSE cresceu 10,10%. | Fixar janela e variáveis-alvo. A melhora simultânea nas médias pode coexistir com perdas individuais. Registrar o que ocorre fora do domínio de treinamento. |

Os 576 pares de PG reutilizam oito sementes em cenários e condições. O total descreve o desenho fatorial, com dependências entre observações. PG usa medianas percentuais por par e EB usa razão de médias. Esses percentuais não devem ser agrupados com uma média entre processos.

## Fontes dos reatores

| Processo e versão | Conferência independente | Alcance |
|---|---|---|
| [APMonitor, Stirred Reactor Control Studio](https://apmonitor.com/apps/reactor/instructions.php), seções 3–4 | Caso 9, ramo instável a 340 K, referência muda para 345 K em 1 min e alimentação para 365 K em 5 min. Janela de 10 min. IAE publicado de 2,69 para MPC e 4,38 K·min para PID. | Caso 9 não tabula RMSE de concentração. O caso 10 publica RMSE após retomada e IAE para outra trajetória. No CSV da aplicação, a coluna de estimativa de concentração se refere a 0,05 min antes do instante da linha. |
| [Long, Polisetty e Gatzke, DYCOPS 2004](https://skoge.folk.ntnu.no/prost/proceedings/dycops04/pdffiles/papers/93.pdf), Figura 2, pp. 4–5 do PDF | CSTR Van de Vusse isotérmico, sensor único de B, perturbação desconhecida em A de alimentação, passo de 0,002 h, 350 movimentos. Horizonte de controle 1, predição 30, penalidade terminal de 100, perturbações em 0,2 e 0,35 h, SP em 0,1 e 0,5 h. | O IAE pode ser integrado da curva vetorial. O erro do A oculto exige simulação própria. O conjunto de resultados da Figura 6 usa outro horizonte e pesos. O próprio artigo limita a certificação global quando expira o tempo permitido. |
| [APMonitor, Batch Reactor Optimization](https://www.apmonitor.com/wiki/index.php/Apps/BatchReactor), objetivo final | O texto reporta B(1)=0,6108, temperatura limitada a [298,398] K. A reprodução por Pontryagin abaixo dá 0,610802920554. | Objetivo econômico determinístico ao fim da batelada. Os sensores, o ruído, o desvio cinético e os erros de estimação do estudo são extensões. |
| [Ławryńczuk, Chemical Engineering Journal 166, 269–287](https://doi.org/10.1016/j.cej.2010.07.065), Tabela 1. [Medi e Asadbeigi, tabela 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC8387913/) | Referência auxiliar de neutralização. A primeira fonte dá h=14,0090 cm e pH=7,0255 para q1=16,6, q2=0,55, q3=15,6 mL/s e Ka1=4,47×10⁻⁷, Ka2=5,62×10⁻¹¹. Uma versão com pK arredondados a 6,35 e 10,25 tabula h=14,0 cm e pH=7,0. | A pequena diferença com a simulação (h=14,00898, pH=7,02579) é compatível com o arredondamento de constantes. Os resultados do controlador Hammerstein da primeira fonte referem-se ao problema multivariável original. |

## Batelada em duas rotas numéricas

A equipe de processo otimizou um perfil de temperatura discretizado. A auditoria explorou a identidade exata entre constantes cinéticas. Defina u = k1 e γ = 620000/4000², de modo que k2 = γu². No problema de Mayer com custo terminal B(1), escolha z=1−pA/pB. As condições necessárias do princípio do máximo, no ramo com pB positivo, fornecem

$$
\dot A=-uA^2,\quad \dot B=uA^2-\gamma u^2B,\quad
\dot z=2uAz+(1-z)\gamma u^2,
$$

$$
u = \operatorname{clip}_{[k_1(298),k_1(398)]}\left(\frac{A^2z}{2\gamma B}\right),\quad
A(0)=1,\ B(0)=0,\ z(1)=1.
$$

Em B=0, usa-se o sinal do termo linear do Hamiltoniano. A integração DOP853 e a busca escalar por z(0) fornecem z(0)=0,0141824376234, A(1)=0,298412726345, B(1)=0,610802920554, C(1)=0,090784353101. A diferença absoluta de 0,000002921 em B frente ao valor publicado cabe no arredondamento a quatro casas decimais. Esta checagem resolve as condições necessárias e concorda com a otimização direta. Um certificado global exigiria uma prova de suficiência ou um limitante global.

Executar `python batch_pmp.py` para regenerar os 501 pontos de `batch_pmp_nominal.csv` (Python, NumPy e SciPy).
