# estabelecimentos.numero

## Tipo e evidências

Número textual de endereço. Separe inteiros canônicos de S/N, intervalos, sufixos e zeros à esquerda.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,791,845 preenchidos, 0 vazios ou nulos, 314,385 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 2.89 / 6.
- Custo comprimido de referência: **133,452 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 6; não ASCII: 150.
- Apenas dígitos ASCII: 57619; alfanuméricos ASCII maiúsculos: 60799; zero inicial em texto com mais de um caractere: 2241.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 1318, 2 → 17746, 3 → 35229, 4 → 10231, 5 → 1084, 6 → 636.
- Distintos amostrais após normalização diagnóstica: 6121 originais, 6116 após trim, 6100 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: - × 7, 0 × 352, NA × 1. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **19 bits** por preenchido. Com ausência no mesmo alfabeto, **19 bits** por posição e **177,631 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 177,631 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 3710 vezes, e houve 65404 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 149800 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 154967 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
