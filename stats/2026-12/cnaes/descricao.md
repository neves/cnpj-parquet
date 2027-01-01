# cnaes.descricao

## Tipo e evidências

Rótulo UTF-8 do catálogo cnaes. Compartilhe descrições idênticas por referência sem fundir códigos. Compare front coding com Zstd.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 1,359 registros, 1,359 preenchidos, 0 vazios ou nulos, 1,355 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 6 / 51.91 / 150.
- Custo comprimido de referência: **0,021 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 1,359 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 1214.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 0; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 19 → 23, 29 → 23, 32 → 32, 34 → 28, 36 → 27, 39 → 23, 40 → 30, 44 → 27, 45 → 25, 46 → 23, 47 → 23, 50 → 23.
- Distintos amostrais após normalização diagnóstica: 1355 originais, 1355 após trim, 1355 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **11 bits** por preenchido. Com ausência no mesmo alfabeto, **11 bits** por posição e **0,002 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 0,000 MB e fluxo de IDs preenchidos de 0,002 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 2 vezes, e houve 1356 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 20105 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 24372 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
