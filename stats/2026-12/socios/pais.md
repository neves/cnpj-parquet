# socios.pais

## Tipo e evidências

Chave candidata para paises.codigo. Valide cobertura por anti-join e preserve códigos órfãos com escape. IDs estáveis permitem compartilhar o catálogo.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 28,823,038 registros, 96,373 preenchidos, 28,726,665 vazios ou nulos, 198 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 3 / 3.00 / 3.
- Custo comprimido de referência: **0,459 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,792 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 65575; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 217; alfanuméricos ASCII maiúsculos: 217; zero inicial em texto com mais de um caractere: 34.
- Comprimentos mais frequentes, em caracteres e ocorrências: 3 → 217.
- Distintos amostrais após normalização diagnóstica: 42 originais, 42 após trim, 42 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **8 bits** por preenchido. Com ausência no mesmo alfabeto, **8 bits** por posição e **28,823 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 3,603 MB e fluxo de IDs preenchidos de 0,096 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 42 vezes, e houve 434 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 380 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 817 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
