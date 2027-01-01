# estabelecimentos.nome_cidade_exterior

## Tipo e evidências

Cidade no exterior. Teste dicionário condicionado por país e fluxo esparso.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 44,082 preenchidos, 74,747,763 vazios ou nulos, 6,381 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 8.69 / 54.
- Custo comprimido de referência: **0,364 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 66200; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 1; alfanuméricos ASCII maiúsculos: 35; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 1, 5 → 5, 6 → 7, 7 → 7, 8 → 3, 9 → 8, 10 → 8, 11 → 3, 16 → 1, 17 → 1.
- Distintos amostrais após normalização diagnóstica: 35 originais, 35 após trim, 35 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **13 bits** por preenchido. Com ausência no mesmo alfabeto, **13 bits** por posição e **121,537 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 0,072 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 4 vezes, e houve 89 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 306 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 574 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
