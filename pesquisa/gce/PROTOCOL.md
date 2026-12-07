# GCE, protocolo inicial de 29 de novembro de 2026

Base preservada: `main` em `f4444d4c238291b8633743930249ee387ad94541`. Todos os artefatos novos ficam nesta subárvore. A sessão não altera equações, parâmetros nominais ou ativos históricos.

## Pergunta confirmatória do ensaio de duas decisões

Calcular o risco mínimo sob duas hipóteses composicionais e ações finitas antes e depois de uma observação gaussiana. A primeira ação pode afetar a separação dos dados e os custos futuros. Quantificar o desempenho recuperável por algoritmos e por uma análise química adicional no mesmo jogo. A prova analítica na qual se baseia o cálculo usa o envelope inferior das perdas no espaço das razões de chances. O ensaio é prospectivo da sessão e deliberadamente diferente das campanhas de novembro.

- PG: port SI de modeloCT, commit 165690cb13a5c4f903193bc2e8e5b1967594d916. Variar a composição inicial somente na direção de capacidade calorífica constante. EB: reconstrução do primeiro reator a calor removido constante, commit 17979e2e047fd743c510cda65d258df6c900b6d0. Variar em sentidos opostos CEB e CB mantendo a soma das concentrações e T.
- Primeira ação possível: −12%, zero ou +12% em relação à vazão nominal da camisa no PG ou etileno no EB, mantida por dois passos. Segunda ação: −24%, −12%, zero, +12%, +24%, mantida por oito passos (PG) ou seis (EB). Os dois mundos têm o mesmo conjunto de ações.
- Custo médio adimensional por passo: erro quadrático de produto dividido pela escala ao quadrado (0,15 kmol/m³ de PG ou 0,015 de fração molar de EB), mais 0,015 vezes o quadrado do desvio fracionário da ação dividido por 0,12. Usar parênteses: 0,015·(desvio/0,12)². Mesma referência e mesmo custo para cada comparador da célula.
- Dois pares químicos em cada série. Desenvolvimento: semidesvio inicial 0,18 kmol/m³ para PG ou 0,05 kmol/m³ para EB, alvo nominal. Validação: semidesvio 0,30 no PG ou 0,12 no EB, com deslocamentos negativo e positivo do alvo (±0,08 kmol/m³ ou ±0,008 de fração). Em cada célula usar os três priors 0,2, 0,5 e 0,8. Não ajustar o método com a validação.
- Duas leituras térmicas no tempo, variâncias históricas do port PG e desvio de 0,25 °C para EB, independentes. Quando presente, uma análise independente de produto no fim do primeiro segmento, desvio de 0,10 kmol/m³ (PG) ou 0,007 (fração EB). Divulgar separadamente o valor bruto da análise, sem preço laboratorial imputado.
- Comparadores: oráculo informado desde o início, ótimo causal térmico, ótimo com análise, política MAP e vazões nominais; registrar também primeira ação fixada no nominal. O cálculo exato no espaço de políticas vale para os custos de trajetória fornecidos numericamente e o modelo de ruído especificado. Repetir com integração temporal refinada. Preservar células nulas ou com pouca oportunidade e publicar dados por célula.
- O ranking ou percentual deste ensaio não estima a fração de perda nas políticas contínuas de novembro. Inspecionar também a física calorimétrica no PG, o equilíbrio/retirada de calor no EB e as comparações originais de novembro. Manter custos de energia de atuador como aproximações explicitamente rotuladas.

## Demais frentes

Revisar equivalências antes de chamar qualquer fórmula de descoberta. Verificar limites por Bellman, posterior e sobreposição contra exemplos com sondagem. Usar pelo menos um problema sequencial resolvível e verificar lemas simbólicos quando viável. Manter resultados negativos e distinguir integral analítica, integração numérica e execução em planta.
