# estabelecimentos.complemento

## Tipo e evidências

Complemento de endereço. Teste tokens e modelos de sala, andar e bloco com escape literal.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 30,642,858 preenchidos, 44,148,987 vazios ou nulos, 5,742,666 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 12.96 / 156.
- Custo comprimido de referência: **179,677 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 39160; nulos: 0; somente espaços: 0; espaços nas bordas: 1132; não ASCII: 185.
- Apenas dígitos ASCII: 118; alfanuméricos ASCII maiúsculos: 7426; zero inicial em texto com mais de um caractere: 6.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 5558, 5 → 527, 6 → 2907, 7 → 3878, 8 → 2442, 9 → 1555, 10 → 819, 11 → 570, 14 → 596, 15 → 812, 16 → 623, 17 → 782.
- Distintos amostrais após normalização diagnóstica: 12287 originais, 12138 após trim, 12105 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: - × 21, 0 × 2, N × 3. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **23 bits** por preenchido. Com ausência no mesmo alfabeto, **23 bits** por posição e **215,027 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 88,098 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 4232 vezes, e houve 42022 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 145016 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 166732 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
