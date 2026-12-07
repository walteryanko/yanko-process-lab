# Custo de atuação e nova confirmação do CSTR exotérmico

## Dados e reprodução

O extrato `base_20261123.zip` contém apenas arquivos necessários retirados sem alteração de `Yanko_Pesquisa_Quatro_Reatores.zip`, a campanha do Yanko ProcessLab de 23 de novembro. O modelo exotérmico está em `Yanko_Quatro_Reatores/exotermico/campaign.py` dentro desse extrato, incluindo termopar, função de balanço, controle e sintonia. A análise conserva o modelo, unidades e condições experimentais da campanha. A documentação de origem e o pacote integral estão disponíveis no [relatório](https://chatgpt.com/library?file_id=libfile_c0a9fdd22b7881918ee6f0788019fc6d&account_id=personal) e no [pacote integral](https://chatgpt.com/library?file_id=libfile_fbb8ab66d6a88191a6d57bd2de39beef&account_id=personal).

Rode os comandos nesta pasta. O primeiro usa a biblioteca padrão. O segundo requer NumPy, SciPy e CasADi para a grade inicial da batelada. O terceiro requer NumPy e SciPy.

```bash
python recalcular.py --pacote base_20261123.zip
python selecao_com_teto.py base_20261123.zip
python confirmacao_exotermico.py base_20261123.zip
```

## Como interpretar os arquivos

- `episodios.csv` contém as perdas e a variação total do comando de cada par finalista original e sua referência nos episódios de teste. `compromisso_com_atuacao.csv` compara os dois. Dupla com TV até base exige dois erros estritamente menores e variação total individual menor ou igual à variação da referência no mesmo episódio. A coluna 110pct aplica um teto de 110% à mesma medida.
- `peso_de_indiferenca_TV` é um diagnóstico de sensibilidade. Se F é o máximo das razões das médias de estimação e controle e V a razão das médias das variações totais, o ponto em que o finalista e a referência empatam no critério F + λV é λ = (1 − F)/(V − 1). Supõe V > 1 e F < 1, condições verificadas nos quatro finalistas históricos. Os pesos são adimensionais e não representam custo econômico medido.
- `selecao_com_teto.csv` contém uma nova decisão com a grade inicial de cada caso. A regra exclui candidatos cuja variação total média em desenvolvimento excedeu 110% da média da referência. Entre os restantes, escolhe o menor máximo entre as razões médias de estimação e controle e usa a soma dessas razões no desempate. Esse teto é um critério ilustrativo. O teste histórico reservado mede generalização por sementes. O cenário de estresse da batelada e os quatro reatores não compartilham uma única definição de perda de controle.
- `confirmacao_exotermico_episodios.csv` e `confirmacao_exotermico_resumo.csv` contêm simulações novas para o par escolhido sob o teto: EKF com perturbação térmica + linearização entrada–saída com PI residual, com ganhos 6 e 5,4 na convenção da implementação. Referência LKF com carga + PI térmico de ganho 4. São 16 novas sementes (81001–81016), quatro famílias no conjunto primário e uma quinta família de estresse separada. Cada linha do resumo apresenta médias; o máximo de temperatura é o maior de todo o conjunto. ICs marginais de 95% percentis de 10.000 reamostragens pareadas das 16 sementes, conservando as famílias. O modelo usa a mesma semente para a sequência de ruído e distúrbios exógenos dos dois pares. Variação total é a soma dos módulos dos incrementos do comando. O cálculo não mede energia.

Fontes públicas de referência do benchmark exotérmico e do lote são os exemplos APMonitor, descritos no relatório original.
