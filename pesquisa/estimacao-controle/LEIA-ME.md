# ProcessLab • estimação e controle a partir de quatro leituras matemáticas

O arquivo ProcessLab_Estimacao_e_Controle.pdf apresenta as conclusões em nove páginas. O resultado principal está em EB_R1/final_summary.csv. A coluna *_gain_pct positiva significa redução da perda em relação ao PI + EKF informado da lei térmica verdadeira. O PDF usa a variação assinada correspondente, negativa nas reduções.

| Pasta | Conteúdo | Onde começar |
| --- | --- | --- |
| PG_SI | Composições indistinguíveis, MPC, decisão de análise química, filtro teta e orçamento | LEIA-ME.md, resumo.csv, theta_resumo.csv e orcamento_resumo.csv |
| PG_dissertacao | Modelo original com inventários conhecidos, contraste de controladores/estimadores e soma de caminhos verificada | README.md, bootstrap_pg.csv e banco_confirmacao_resumo.csv |
| EB_R1 | Banco de leis térmicas, projeção de inventários, covariância de posto dois, controle híbrido por probabilidade e reciclo | LEIA-ME.md, final_summary.csv, final.csv e final_minimax.csv |
| CSTR_Seborg | EKF, EKF aumentado e IMM; MPC com perturbações isoladas e combinadas | README.md, summary.csv e factor_summary.csv |
| Produto_covariancia_PG | Teste compilado de fatoração local do produto FPFᵀ | README.md e result.json |
| Auditoria_Historica | Quatro reatores de 23/11, seleção sob teto de atuação e confirmação APMonitor com sementes novas | LEIA_ME.md e confirmacao_exotermico_resumo.csv |

As pastas são independentes. Rode cada sequência da sua própria pasta. As tabelas acompanham o pacote para leitura sem executar código. Node 24 ou superior atende ao PG em SI. As campanhas Python usam NumPy, SciPy, pandas, compilador C ou CasADi conforme o README de cada pasta. Cada reator define entrada, alvo, unidades, teto e tempo de amostragem próprios. A coluna TV é movimento total e não consumo de energia.

Em PG_SI a expectativa uniforme publicada (64 das 128 partidas) é a média aritmética das colunas correspondentes das linhas always e minimax; lottery registra um sorteio específico. Os bancos de modelos, filtros teta, estimadores bayesianos, extensão de reação e MPC têm antecedentes. O objeto desta pesquisa é a formulação e avaliação nos problemas apresentados. Foi realizada pesquisa bibliográfica direcionada; prioridade ou ineditismo mundial não foram estabelecidos.
