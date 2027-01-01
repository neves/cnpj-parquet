# CNPJ em Parquet · 2026-12

O workflow manual **CNPJ 2026-12** converte os 37 ZIPs da [competência de dezembro](https://dados-abertos-rf-cnpj.casadosdados.com.br/arquivos/2026-12-13/) e publica um arquivo por ZIP no [release 2026-12](https://github.com/neves/cnpj-parquet/releases/tag/2026-12). Os nomes preservam a partição, por exemplo `Estabelecimentos7.parquet`.

Em **Actions → CNPJ 2026-12 → Run workflow**, use a branch main. A compilação é compartilhada. Até dez conversões rodam ao mesmo tempo. A publicação confere os nomes, o total de 74.791.845 estabelecimentos e os anexos do rascunho antes de torná-lo público. Uma nova execução não substitui um release publicado.

## Conversão local

Com Rust e unzip instalados, execute em uma pasta que contenha o ZIP da Receita com um único CSV sem cabeçalho.

```sh
cargo run --release --locked -- Estabelecimentos7.zip
```

A saída fica ao lado do ZIP. O conversor interpreta Latin-1 e separador ponto e vírgula. Todas as colunas são texto UTF-8, inclusive datas, códigos com zeros à esquerda e campos vazios. Arquivos com CNPJ exigem oito dígitos na raiz e, para estabelecimentos, quatro na ordem. Cada partição é preparada em memória e gravada em Parquet com Zstd, em ordem de raiz, ordem e DV quando aplicáveis. Empates e tabelas de domínio mantêm a ordem original.

As partições são independentes. Não há deduplicação entre ZIPs, junções, comparação histórica nem dependência de SQLite. O uso de memória cresce com o tamanho descompactado de uma partição.
