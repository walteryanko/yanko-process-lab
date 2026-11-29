# Etilbenzeno: os finalistas de novembro sob a mesma perturbação

O candidato de 26/11 reduziu simultaneamente o IAE de rastreamento e o RMSE da estimativa da fração molar de etilbenzeno em 30 dos 32 pares frente ao PI informado, em 5 de 32 frente ao H16 de 22/11 e em zero de 32 frente ao NMPC40 de 22/11. O NMPC40 rastreou melhor nas quatro combinações de perturbação regulatória e modelo térmico. Este ensaio compara três políticas de informação parcial e um PI com conhecimento privilegiado da lei térmica. Nenhum dos quatro recebe as concentrações verdadeiras. O PI conhece a lei simulada, mas não é um oráculo de custo ótimo.

## Desenho pareado

O protocolo foi salvo antes das simulações, SHA-256 `deef4c76174dd10042adb581920e228195a8c068c25c4a393509eef319a708de`. Os 192 episódios abrangem oito sementes consecutivas inéditas (926112901–926112908), duas leis térmicas, dois degraus regulatórios e um estresse. Os 48 mundos são compartilhados pelos quatro braços. Não houve calibração nesses episódios.

* A planta é o R1 não linear reduzido de 26/11. Há um sensor de temperatura com ruído gaussiano de desvio 1,5 °C. No regime normal, a fita exógena comum aplica ruído relativo de 1% às quatro primeiras entradas e absoluto de 0,2 °C às três temperaturas de alimentação. A referência de fração molar é 0,28110786745. A duração é 10 h, em 400 intervalos de 90 s. O comando é o fluxo de etileno relativo ao nominal, em [0,04; 2,00], com amplitude máxima de incremento 0,12 por amostra. Nenhum método impõe um teto térmico duro.
* Aos 5 h eleva-se o fluxo de benzeno em 50% ou reduz-se o reciclo em 50%. No estresse independente, as três constantes de velocidade são multiplicadas por [1,25; 0,90; 1,10], o ruído de entrada é triplicado e vinte medições são suprimidas. O desvio do termômetro disponível continua 1,5 °C.
* Os estados iniciais da planta e a média inicial estimada são iguais em todos os braços. O desvio inicial estimado tem quatro componentes em kmol/m³ e uma em °C, [0,006; 0,22; −0,12; 0,04; 1,5]. Os filtros e suas covariâncias iniciais, a mistura das estimativas e os horizontes são os do candidato congelado. O H16 mistura comandos com horizonte de 16 amostras. O NMPC40 usa o mesmo banco que H16, quatro blocos, horizonte de 40 amostras, objetivo médio posterior sobre as duas leis, SLSQP com até 45 iterações e ftol=1e−7. O método de 26/11 seleciona entre PI e uma grade de nove comandos por um teste de reciclo e probabilidade posterior.
* O IAE integra |xEB − referência| por retângulos direitos, em h·fração molar. O RMSE calcula o desvio quadrático médio da estimativa posterior em relação à fração molar verdadeira. Foram apurados na janela inteira 0–10 h e separadamente de 5–10 h. TV soma os módulos dos incrementos do comando normalizado. Os extremos térmicos referem-se à malha de amostragem. A pontuação e a fita seguem a convenção de 26/11. A campanha nativa de 22/11 usava outra fita de ruído e uma quadratura com ponto intermediário.
* No teste cruzado recuperaram-se as funções originais de cada candidato em cópias temporárias. Em duas combinações de lei e perturbação da confirmação de 22/11 foram reproduzidos H16 e NMPC40 contra as linhas originais da semente 970101. As 12 diferenças absolutas de IAE, RMSE e TV foram ≤ 4,00 × 10⁻¹⁵. A confirmação completa dos dois braços de 26/11 já integra o replay original de 864 episódios.

## Resultados

Variações da razão das médias do candidato de 26/11 frente ao NMPC40 no conjunto primário. Entre colchetes aparecem os intervalos percentis de 95% em 10.000 reamostragens pareadas das oito sementes. Esses intervalos condicionais têm amostra pequena e não abrangem incerteza sobre a planta, probabilidades de cenários ou adaptações pós-publicação dos comparadores.

| Modelo e degrau | Δ IAE em 0–10 h | Δ RMSE em 0–10 h | Δ IAE em 5–10 h |
|---|---:|---:|---:|
| Q fixo, benzeno | +2,02% [1,48; 2,54] | −0,36% [−0,52; −0,20] | +6,60% [3,11; 9,77] |
| Q fixo, reciclo | +8,30% [4,29; 13,62] | −1,10% [−1,41; −0,81] | +18,56% [8,98; 31,76] |
| Gradiente, benzeno | +4,15% [3,62; 4,64] | −0,18% [−0,42; 0,06] | +15,81% [13,26; 19,58] |
| Gradiente, reciclo | +5,90% [5,20; 6,70] | −0,49% [−0,63; −0,35] | +34,20% [28,74; 41,65] |

Nos 32 pares primários a queda dos dois erros e TV sem aumento ocorreu em 30/32, 5/32 e 0/32 nas comparações com PI, H16 e NMPC40, respectivamente. Nos 16 pares de estresse ocorreram 1, 2 e 5 vitórias em ambos os erros, e 1, 2 e zero quando se impõe a condição de TV. Com Q fixo no estresse, o candidato de 26/11 teve IAE médio 0,36% maior e RMSE 0,52% maior que o PI informado. Todos os 8 episódios de Q fixo e queda de reciclo em cada braço passaram abaixo de 140,85 °C, temperatura da utilidade alternativa. Os menores valores amostrados foram 83,01 °C para PI e 104,58 a 105,05 °C para os três métodos com banco. A remoção prescrita de calor do modelo de Q fixo continua nesse regime; a interpretação industrial do ganho em IAE sob essa hipótese exige verificar o sistema real de resfriamento.

A janela de parede da confirmação foi 14:26:09–14:26:58 UTC em 29/11/2026 (48,26 s incluindo verificações e a inicialização). Para os 192 episódios novos foram 39,36 s, três processos, um thread de BLAS por processo. Todos concluíram 400 passos. Em 19.200 passos do NMPC40 não houve sinalização de não convergência ou retorno à última ação. As medianas por passo de CPU de planta + filtro + controle foram 0,0842 ms para o PI, 0,1750 ms para o H16, 0,2433 ms para o método de 26/11 e 5,3718 ms para NMPC40. As medidas excluem a compilação e o carregamento iniciais. A referência é uma comparação com os horizontes de origem e recursos relatados. Não se obteve o ótimo sob um orçamento rígido de CPU igual.

O confronto mostra uma troca reproduzível entre rastreamento, estimação e recursos para essas políticas. Não fornece um limite inferior do ótimo em crenças e não separa percentualmente a perda algorítmica da informacional. O conhecimento de apenas Q constante ou Q proporcional ao gradiente tampouco elimina incerteza nos balanços reais.

## Dados e repetição

`ponte_eb.py` lê os pacotes intactos de 22/11 e 26/11. `analisar_ponte_eb.py` reproduz a figura e os intervalos diretamente a partir do arquivo desta campanha `resultados/ponte_eb_episodios.csv`. Os demais arquivos `ponte_eb_*` preservam a verificação das linhas de origem, a aferição de recursos e todos os contrastes. Ver `REPRODUCAO.md` para a disposição de arquivos e versões. Um clone novo, sem as fontes históricas, já contém os 192 registros novos e pode regerar a figura e tabelas de intervalos de confiança. A reexecução integral dos controladores requer os dois pacotes de origem identificados por hash no inventário.
