# estabelecimentos.ddd_2

## Tipo e evidências

Componente telefônico textual. Compare inteiros com largura conhecida, dicionários por região e escape para exceções. Preserve zeros e variantes.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 6,173,960 preenchidos, 68,617,885 vazios ou nulos, 162 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 2.56 / 4.
- Custo comprimido de referência: **11,814 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 62334; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 3910; alfanuméricos ASCII maiúsculos: 3910; zero inicial em texto com mais de um caractere: 1082.
- Comprimentos mais frequentes, em caracteres e ocorrências: 2 → 2833, 4 → 1077.
- Distintos amostrais após normalização diagnóstica: 73 originais, 73 após trim, 73 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **8 bits** por preenchido. Com ausência no mesmo alfabeto, **8 bits** por posição e **74,792 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 6,174 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1077 vezes, e houve 7226 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 4208 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 9310 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
