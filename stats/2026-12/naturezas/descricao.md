# naturezas.descricao

## Tipo e evidências

Rótulo UTF-8 do catálogo naturezas. Compartilhe descrições idênticas por referência sem fundir códigos. Compare front coding com Zstd.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 94 registros, 94 preenchidos, 0 vazios ou nulos, 93 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 5 / 35.93 / 72.
- Custo comprimido de referência: **0,001 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 94 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 3.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 0; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 17 → 3, 19 → 4, 23 → 5, 27 → 3, 30 → 4, 31 → 3, 36 → 3, 37 → 5, 41 → 3, 42 → 5, 43 → 3, 45 → 6.
- Distintos amostrais após normalização diagnóstica: 93 originais, 93 após trim, 93 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **7 bits** por preenchido. Com ausência no mesmo alfabeto, **7 bits** por posição e **0,000 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 0,000 MB e fluxo de IDs preenchidos de 0,000 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 2 vezes, e houve 94 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 1281 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 1475 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
