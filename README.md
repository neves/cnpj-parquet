# CNPJ em Parquet

O workflow **CNPJ mensal** verifica os [releases](https://github.com/neves/cnpj-parquet/releases) diariamente às 09h17 de Brasília. A partir do dia 15 procura a primeira competência pendente desde dezembro de 2026. Se faltar algum dos 37 ZIPs no [espelho](https://dados-abertos-rf-cnpj.casadosdados.com.br/arquivos/) ou uma etapa falhar, volta a tentar no dia seguinte, inclusive na virada do mês. Após publicar, só a verificação diária permanece ativa até o próximo dia 15.

Em **Actions → CNPJ mensal → Run workflow**, a execução manual segue a mesma regra. O conversor é compilado uma vez. Cada ZIP tem um job próprio, com até dez simultâneos. Os logs separam download, staging, ordenação, escrita, validação e publicação. A publicação confere os 37 nomes e os anexos antes de abrir o release. A contagem de 74.791.845 estabelecimentos é específica de dezembro de 2026.

## Conversão local

Com Rust e unzip instalados, execute em uma pasta que contenha o ZIP da Receita com um único CSV sem cabeçalho.

```sh
cargo run --release --locked -- Estabelecimentos7.zip
```

A saída fica ao lado do ZIP. O conversor interpreta Latin-1 e separador ponto e vírgula. Todas as colunas são texto UTF-8, inclusive datas, códigos com zeros à esquerda e campos vazios. Arquivos com CNPJ exigem oito dígitos na raiz e, para estabelecimentos, quatro na ordem. Cada partição é preparada em memória e gravada em Parquet com Zstd, em ordem de raiz, ordem e DV quando aplicáveis. Empates e tabelas de domínio mantêm a ordem original.

As partições são independentes. Não há deduplicação entre ZIPs, junções, comparação histórica nem dependência de SQLite. O uso de memória cresce com o tamanho descompactado de uma partição.
