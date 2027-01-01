# estabelecimentos-anexo.bairro

## Tipo e evidências

Nome de bairro. Compare dicionário por município e previsão por CEP com escape para divergências.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,791,845 preenchidos, 0 vazios ou nulos, 1,116,132 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 11.75 / 50.
- Custo comprimido de referência: **218,673 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 11; não ASCII: 1184.
- Apenas dígitos ASCII: 9; alfanuméricos ASCII maiúsculos: 30016; zero inicial em texto com mais de um caractere: 3.
- Comprimentos mais frequentes, em caracteres e ocorrências: 6 → 16798, 7 → 3379, 8 → 4079, 9 → 3898, 10 → 5375, 11 → 3827, 12 → 3590, 13 → 4174, 14 → 3244, 15 → 3133, 16 → 2089, 17 → 1950.
- Distintos amostrais após normalização diagnóstica: 16844 originais, 16837 após trim, 16597 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: - × 3, N/A × 1, NÃO INFORMADO × 297. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **21 bits** por preenchido. Com ausência no mesmo alfabeto, **21 bits** por posição e **196,329 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 196,329 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 13952 vezes, e houve 61955 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 315266 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 248998 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
