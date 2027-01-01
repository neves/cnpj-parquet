# empresas.porte_empresa

## Tipo e evidências

Enum de porte cadastral. O código 00 tem significado próprio no layout da Receita.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 71,476,474 registros, 71,471,689 preenchidos, 4,785 vazios ou nulos, 3 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 2 / 2.00 / 2.
- Custo comprimido de referência: **8,940 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,791 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65791; alfanuméricos ASCII maiúsculos: 65791; zero inicial em texto com mais de um caractere: 65791.
- Comprimentos mais frequentes, em caracteres e ocorrências: 2 → 65791.
- Distintos amostrais após normalização diagnóstica: 3 originais, 3 após trim, 3 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **2 bits** por preenchido. Com ausência no mesmo alfabeto, **2 bits** por posição e **17,869 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 8,935 MB e fluxo de IDs preenchidos de 17,868 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 49443 vezes, e houve 17409 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 12493 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 15995 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
