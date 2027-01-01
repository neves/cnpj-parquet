# estabelecimentos-anexo.logradouro

## Tipo e evidências

Nome de via. Compare dicionários global, por município e por CEP, preservando a grafia.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,791,845 preenchidos, 0 vazios ou nulos, 5,401,418 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 15.52 / 60.
- Custo comprimido de referência: **498,339 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 87; não ASCII: 1833.
- Apenas dígitos ASCII: 709; alfanuméricos ASCII maiúsculos: 10666; zero inicial em texto com mais de um caractere: 158.
- Comprimentos mais frequentes, em caracteres e ocorrências: 9 → 2724, 10 → 2808, 11 → 3005, 12 → 3889, 13 → 4370, 14 → 4682, 15 → 4047, 16 → 3635, 17 → 3441, 18 → 2936, 19 → 2598, 20 → 2495.
- Distintos amostrais após normalização diagnóstica: 43377 originais, 43354 após trim, 43171 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: N × 2, N/A × 1. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **23 bits** por preenchido. Com ausência no mesmo alfabeto, **23 bits** por posição e **215,027 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 215,027 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 202 vezes, e houve 66183 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 533433 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 511005 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
