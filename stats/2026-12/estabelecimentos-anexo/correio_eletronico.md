# estabelecimentos-anexo.correio_eletronico

## Tipo e evidências

Correio eletrônico. Separe local e domínio reversivelmente, com dicionário de domínios e escape para texto irregular.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 52,987,519 preenchidos, 21,804,326 vazios ou nulos, 36,559,779 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 25.36 / 115.
- Custo comprimido de referência: **527,593 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 26006; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 8.
- Apenas dígitos ASCII: 2; alfanuméricos ASCII maiúsculos: 2; zero inicial em texto com mais de um caractere: 7.
- Comprimentos mais frequentes, em caracteres e ocorrências: 19 → 1634, 20 → 2001, 21 → 2503, 22 → 3047, 23 → 3582, 24 → 3702, 25 → 3695, 26 → 3457, 27 → 3173, 28 → 2569, 29 → 1976, 30 → 1556.
- Distintos amostrais após normalização diagnóstica: 38772 originais, 38772 após trim, 38694 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: - × 1, 0 × 1. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **26 bits** por preenchido. Com ausência no mesmo alfabeto, **26 bits** por posição e **243,073 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 172,209 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 158 vezes, e houve 48978 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 468797 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 505296 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
