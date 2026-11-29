# Desafio de conservação de inventários

O ensaio principal permite incerteza nas quantidades de matéria inicialmente carregadas. Uma objeção de engenharia é que registros de carga e vazões podem identificar os inventários. Esta análise secundária foi formulada após o resultado primário. Mantém as 9 condições, os sensores, as grades, a política de prefixo, a propagação e os custos, e substitui apenas a direção da incerteza inicial por uma direção estequiométrica em cada reator.

No PG, duas combinações de massa são \(I_A=C_A+C_C\) e \(I_B=C_B+C_C\). Elas obedecem \(\dot I_A=F_{A0}/V-DI_A,\quad \dot I_B=F_{B0}/V-DI_B\). Com inventários iniciais e entradas integralmente conhecidos, esses valores são determináveis. O par de capacidade térmica constante do ensaio primário altera \(I_A\); esse conhecimento já exclui a dupla. Para respeitar os inventários, o novo par segue \(v=(-1,-1,1,0,0,0)\), a extensão da reação. Varia-se a conversão reagida a temperatura e capacidade de alimentação inicial comuns.

No EB, as linhas conservadas pela matriz estequiométrica representam a quantidade de anéis aromáticos \(B+EB+DEB\) e a quantidade de equivalentes de etileno \(E+EB+2DEB\). A direção \(v=(0,-1/2,1,-1/2,0)\) é metade da terceira coluna de \(\nu\), a transalquilação. Os dois estados têm ambos os inventários e a mesma concentração molar total inicialmente. Sob uma sequência comum de entradas, cada inventário permanece igual entre os dois mundos. Os dados de fluxo determinam sua evolução. A concentração molar total pode evoluir diferentemente quando a taxa global das outras reações difere.

| Central, mesma tela de temperatura | Distância térmica \(d\) | Ações do oráculo, múltiplos de vazão | Perda ótima térmica | Perda com química recente | Perda com química inicial |
|---|---:|---:|---:|---:|---:|
| PG M0 | 41,062683 | 1,350 e 0,650 | \(9,57\times10^{-94}\) | abaixo de \(10^{-94}\) | abaixo de \(10^{-94}\) |
| EB, retirada fixa | 0,002493 | 1,085 e 0,910 | 0,059533 | 0,030990 | 0,018300 |
| EB, retirada com gradiente | 0,002261 | 1,090 e 0,905 | 0,058661 | 0,030534 | 0,018029 |

No PG, o par termicamente invisível anterior era compatível com inventários desconhecidos. O novo par com estoques conhecidos apresenta termometria quase perfeitamente discriminante apesar de pedir ações bastante distintas. O limite por sobreposição do gap térmico é \(5,20\times10^{-94}\), o risco da regra MAP o limita superiormente em \(1,29\times10^{-93}\). O valor intermediário da tabela foi somado diretamente a partir das vantagens, evitando subtração de custos de ordem um. No EB, a quase indistinguibilidade e o custo persistem mesmo ao preservar todos esses inventários. Isso fortalece o diagnóstico local para a reconstrução daquele primeiro reator. A obtenção de novos sensores como requisito universal para EB continuaria exigindo controle ativo, horizonte apropriado e teste em planta.

Foram verificados 27 cenários de modelo, 159 valores de risco, telas com e sem restrição e diferenças máximas dos inventários de \(3,98\times10^{-14}\) kmol/m³. Um cenário PG com perturbação grande já cruza a restrição no prefixo nominal, 346,02 K frente a 344,26 K. O arquivo `empty.csv` registra a impossibilidade da comparação com tela nesse caso. As trajetórias sem tela foram conservadas. O conjunto inclui também o caso de decisão imediata, em que os sensores térmicos ainda são exatamente iguais nas três modelagens. A reciprocidade entre ausência de medição e ausência de composição conhecida deve ser avaliada por janela.

Para reproduzir, na raiz do pacote, execute `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python inventory_appendix/inventory.py`.
