# naturezas.codigo

## Tipo e evidências

Chave do catálogo naturezas. Compare largura decimal, faixa observada, posição densa e delta dos códigos ordenados. Preserve o código original e versione os IDs.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 94 registros, 94 preenchidos, 0 vazios ou nulos, 94 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 4 / 4.00 / 4.
- Custo comprimido de referência: **0,000 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 94 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 94; alfanuméricos ASCII maiúsculos: 94; zero inicial em texto com mais de um caractere: 1.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 94.
- Distintos amostrais após normalização diagnóstica: 94 originais, 94 após trim, 94 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **7 bits** por preenchido. Com ausência no mesmo alfabeto, **7 bits** por posição e **0,000 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 0,000 MB e fluxo de IDs preenchidos de 0,000 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1 vezes, e houve 94 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 214 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 427 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
