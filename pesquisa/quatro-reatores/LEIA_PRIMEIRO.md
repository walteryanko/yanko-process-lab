# Pesquisa sobre seleção de estimadores e controladores em quatro reatores

O relatório principal é **Relatorio_Quatro_Reatores.pdf**. Contém o desenho experimental, as quatro reproduções nominais, os testes reservados, os dois refinamentos confirmatórios e a formulação matemática. Nos diretórios de cada processo estão os dados por episódio e as rotinas. Os percentuais são relativos a uma referência executável no mesmo conjunto de cenários. O relatório identifica separadamente o que cada fonte publicou.

## Conferência rápida

Os arquivos CSV podem ser abertos sem instalar software científico. Em `validacao/holdout_summary.csv`, `est_base` e `est_final` são as médias de RMSE. `ctrl_base` e `ctrl_final` são as médias de IAE ou de arrependimento terminal. A redução percentual é 100 × (1 − final/base). `paired_wins` exige queda dos dois erros no mesmo episódio. `validacao/per_scenario.csv` separa as famílias. `validacao/factorial.csv` contém a troca de cada componente isoladamente.

- `exotermico/RELATORIO.md` cobre termopar, temperatura, C não medida, confronto com o PI/MPC da fonte e seguimento com tolerância no minimax.
- `serie/ESTUDO.md` cobre o Van de Vusse, digitalização da figura original, comparação com dois controladores publicados e contrafactual de patamar prolongado.
- `batelada/LEIA-ME.md` descreve a concentração terminal normalizada, o oráculo, o ensaio esparso de B e a segunda campanha com correção conservadora.
- `neutralizacao/ESTUDO.md` dá os balanços, o modelo de instrumento, o banco de vazões, a reconstrução das figuras publicadas e a perturbação de ácido.
- `auditoria/NOTA.md` reúne a verificação documental, o valor terminal por Pontryagin e as referências históricas de PG e EB.
- `metodo/PROTOCOLO.md` e `metodo/RESULTADOS.md` documentam os critérios de decisão, a busca por coordenadas e a política uniforme. `metodo/mensagens.py` implementa a ablação retrospectiva suplementar descrita no relatório. Seus 8.000 pares de sorteios estão em `metodo/mensagens_replicas.csv`.
- `validacao/LEIA_AUDITORIA.md` documenta o bootstrap, as sementes e a interpretação das ablações.

## Reprodução numérica

Ambiente de referência: Python 3.12, Linux x86-64, dependências em `requirements.txt`. Para a campanha integral do Van de Vusse, é preciso um compilador C++17 POSIX. No Windows, a rota compatível é WSL com g++ instalado. O cálculo é em CPU. As figuras já estão prontas. A extração opcional de vetores exige o PDF correspondente e verifica seu hash. Os CSV extraídos acompanham o pacote, dispensando download para reproduzir as análises.

Em uma cópia descompactada e com ambiente Python ativado:

~~~sh
python -m pip install -r requirements.txt
python reproduzir.py analise
~~~

O modo **analise** reconstrói as escolhas congeladas a partir dos dados de desenvolvimento, os intervalos de 95%, as ablações, a análise das políticas de busca e as figuras do relatório, usando os arquivos de episódios fornecidos. O modo **completa** executa primeiro os quatro simuladores, seus refinamentos, a checagem por Pontryagin e o teste suplementar da grade inicial da batelada, depois repete as análises. Cada execução escreve na própria cópia do pacote. Tempos de computação e hashes dos CSV que incluem as cronometragens variam entre máquinas. Os algoritmos selecionados e os índices científicos são os alvos de reprodução, sujeitos a tolerância numérica.

~~~sh
python reproduzir.py completa
~~~

O relatório editável está em `sintese/Relatorio.tex`. Para recompilar o PDF num sistema com TeX Live, XeLaTeX e Latin Modern instalados, entre em `sintese` e execute `xelatex Relatorio.tex` duas vezes. Os cinco PDFs vetoriais usados nas figuras estão na mesma pasta. O arquivo `SHA256SUMS` verifica a integridade dos arquivos da entrega original antes de uma reexecução.

A execução integral foi repetida em uma segunda pasta e conferida em 15 tabelas da entrega. O registro validacao/reexecucao_integral.csv lista os conjuntos comparados. As tolerâncias numéricas de conferência foram 1e-8 relativa e 1e-10 absoluta. As colunas de tempo de execução foram excluídas dessa comparação.
