# Reproduzir a frente de auditoria

`AUDITORIA.md` incorpora os trabalhos anteriores; `ALIQUOTA_PG.md` documenta a experiência binária adicional. O código desta pasta não distribui as teses, as planilhas particulares e o modelo Simulink original. Seus hashes identificam as fontes que o autor pode fornecer. A auditoria de outubro e o ensaio de alíquota usam somente o repositório público. Para executar todas as verificações de novembro, reúna os seguintes itens.

```
INPUT_DIR/
  PG_Controle_Estimacao_Dados.xlsx
  04_Dados_e_comparacoes.xlsx
  ProcessLab_Codigo_e_Resultados/
    PG_dissertacao/
    PG_SI/
    EB_R1/
```

Com Python, NumPy, pandas, SciPy, openpyxl e compilador C, os comandos seguintes produzem de novo as recontagens, os intervalos bootstrap e a comparação com os episódios arquivados. `reexecutar_26nov.py` copia apenas os fontes necessários a um diretório temporário antes de recompilar e simular. As fontes de referência permanecem intactas. O bootstrap usa a semente 20261129; os replays usam as sementes originais e a mesma história compartilhada por par. A enumeração da alíquota é determinística e não requer semente. Os scripts aceitam os caminhos do usuário.

```
python recontar_historico.py INPUT_DIR resultados
python reexecutar_26nov.py PG INPUT_DIR/ProcessLab_Codigo_e_Resultados resultados
python reexecutar_26nov.py EB-completo INPUT_DIR/ProcessLab_Codigo_e_Resultados resultados
python recontar_outubro.py /caminho/ao/checkout/git resultados
node ensaio_aliquota.mjs INPUT_DIR/ProcessLab_Codigo_e_Resultados/PG_SI/modelo/model.ts resultados
python grafico_auditoria.py resultados
```

A versão pública do `model.ts` encontra-se no commit f4444d4c238291b8633743930249ee387ad94541 em `lib/simulation/model.ts`. A verificação do relatório de outubro requer o commit 165690cb13a5c4f903193bc2e8e5b1967594d916 disponível no checkout. As planilhas de 22/11 são arquivos Excel com valores armazenados. O cálculo das reduções em relação às suas referências usa as métricas individuais, independentemente das colunas de vitórias. A conexão de comando no R2018b foi verificada diretamente no XML do contêiner Simulink. A validação no ambiente nativo MATLAB/Simulink e Aspen não foi executada. Os estados dos artefatos e hashes das entradas extraídas constam no inventário.

A confirmação independente do EB e a recontagem da reserva térmica exigem ambos os pacotes de 22/11, `PG_Controle_Estimacao_Campanha.zip` e `05_EB_campanha_reproduzivel.zip`, cujos SHA-256 estão no inventário. Extraia-os e localize as duas pastas `PG_Campanha` e `EB_Campanha_reproduzivel`: o EB contém os subdiretórios `dupla_termica`, `ensaio`, `controle` e seus módulos dependentes. A confirmação cruzada também requer a pasta `EB_R1` do pacote de 26/11 e o JSON de protocolo ao lado do script. Foram usados Python 3.12.14, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, CasADi 3.8.2 e compilador C. A execução usa Linux com processos fork. O script compila e carrega as funções temporárias antes de medir os episódios. A análise dos resultados, intervalos e gráfico funciona em um clone limpo com NumPy, pandas e Matplotlib, usando a pasta `resultados` entregue.

```
python recontar_22nov.py INPUT_DIR/PG_Campanha INPUT_DIR/EB_Campanha_reproduzivel resultados
python ponte_eb.py INPUT_DIR/EB_Campanha_reproduzivel INPUT_DIR/ProcessLab_Codigo_e_Resultados/EB_R1 resultados --workers 3
python analisar_ponte_eb.py resultados
```
