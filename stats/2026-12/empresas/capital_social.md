# empresas.capital_social

## Tipo e evidências

Montante decimal textual. Teste centavos em inteiro exato, zero implícito e faixa por bloco. Use escape para variações de escala, separador, sinal ou forma literal.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 71,476,474 registros, 71,476,474 preenchidos, 0 vazios ou nulos, 341,771 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 4 / 6.37 / 15.
- Custo comprimido de referência: **58,096 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,791 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 0; zero inicial em texto com mais de um caractere: 16579.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 21565, 5 → 388, 6 → 2785, 7 → 20651, 8 → 16421, 9 → 3455, 10 → 434, 11 → 75, 12 → 14, 13 → 2, 15 → 1.
- Distintos amostrais após normalização diagnóstica: 1155 originais, 1155 após trim, 1155 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **19 bits** por preenchido. Com ausência no mesmo alfabeto, **19 bits** por posição e **169,757 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 8,935 MB e fluxo de IDs preenchidos de 169,757 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 16578 vezes, e houve 49096 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 102790 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 66812 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
