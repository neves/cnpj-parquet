# socios.faixa_etaria

## Tipo e evidências

Enum de faixa etária. Preserve códigos de ausência e faixas com significado distinto.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 28,823,038 registros, 28,823,038 preenchidos, 0 vazios ou nulos, 10 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 1.00 / 1.
- Custo comprimido de referência: **9,532 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,792 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65792; alfanuméricos ASCII maiúsculos: 65792; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 65792.
- Distintos amostrais após normalização diagnóstica: 10 originais, 10 após trim, 10 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: 0 × 1666. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **4 bits** por preenchido. Com ausência no mesmo alfabeto, **4 bits** por posição e **14,412 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 3,603 MB e fluxo de IDs preenchidos de 14,412 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 14692 vezes, e houve 52486 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 44174 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 43367 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
