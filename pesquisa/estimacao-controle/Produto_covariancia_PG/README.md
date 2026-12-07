# Propagação de covariância no reator de propilenoglicol

Este ensaio mede quanto custa calcular a parcela F P Fᵀ de uma previsão de covariância com F e P já disponíveis. F é a Jacobiana analítica de um subpasso de Euler de comprimento 0,001 no tempo do modelo. As equações são as da [transcrição SI do modelo de Walter Yanko](https://github.com/walteryanko/yanko-process-lab/blob/f4444d4c238291b8633743930249ee387ad94541/lib/simulation/model.ts). A licença do modelo acompanha este ensaio.

## Algoritmo

No modelo, a mesma taxa de reação r = k(T)·CA consome A e B e forma C. Seja v um vetor, a = 1 − h·vazão/volume e d = h·[k(T) v_A + CA k'(T) v_T]. As quatro primeiras componentes de Fv são a·v_A − d, a·v_B − d, a·v_C + d e a·v_M. As linhas térmicas seguem as derivadas do balanço de energia e da camisa. Essa identidade permite calcular d uma vez e reutilizá-lo nos três balanços. A função aplica o mapa duas vezes, com a transposição apropriada, para obter F P Fᵀ.

A inspiração vem da distinção entre multiplicação de matrizes genéricas e produtos com fatores admitindo identidades bilineares. O ensaio não depende da validade do resultado sobre o expoente 9/4. A fatoração decorre da estequiometria do PG. O valor esperado de P em aritmética exata é igual nos três métodos.

## Reprodução

Execute `python run.py` no Linux com Python 3, NumPy e GCC. O programa compila o código C em uma pasta temporária. O arquivo `result.json` preserva a execução usada no relatório.

- 512 estados e entradas sintéticos nos intervalos explícitos de `generate()`, semente 1327. Não foram amostrados de uma simulação fechada. A verificação por diferenças centradas usa os primeiros 20 pontos.
- P simétrica definida positiva em cada ponto, formada por L Lᵀ + 0,001 I com L aleatória.
- Três implementações C compiladas juntas com GCC em modo O3 e arquitetura nativa. A primeira explora a simetria de saída. A segunda e a terceira têm o mesmo padrão de zeros. A terceira também compartilha a influência da taxa de reação.
- Cada lote de 512 produtos executa em uma thread. As funções têm uma chamada de aquecimento cada. Os três métodos rodam em ordem cíclica por 240 repetições. Os percentis se referem ao tempo de uma chamada de lote dividido por 512 e incluem sua chamada Python/C. A dispersão e os tempos absolutos podem mudar com a máquina e a carga.
- Referência numérica independente da implementação C dos produtos, `F @ P @ F.T` avaliada por NumPy. O benchmark exige erro relativo de Frobenius inferior a 1e-13 para cada método e erro absoluto máximo da Jacobiana analítica inferior a 1e-7 contra diferenças centradas.
- O cronômetro cobre apenas o produto de covariância. O laboratório não cronometrou integração RK4, cálculo de Jacobiana, correção com medições, controladores ou malha fechada neste ensaio.
