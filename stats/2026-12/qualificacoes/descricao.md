# qualificacoes.descricao

## Tipo e evidências

Rótulo UTF-8 do catálogo qualificacoes. Compartilhe descrições idênticas por referência sem fundir códigos. Compare front coding com Zstd.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 68 registros, 68 preenchidos, 0 vazios ou nulos, 68 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 3 / 26.63 / 69.
- Custo comprimido de referência: **0,001 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 68 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 45.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 0; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 3 → 2, 5 → 2, 7 → 2, 8 → 2, 10 → 6, 11 → 2, 13 → 4, 17 → 5, 18 → 3, 19 → 3, 20 → 2, 45 → 5.
- Distintos amostrais após normalização diagnóstica: 68 originais, 68 após trim, 68 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **7 bits** por preenchido. Com ausência no mesmo alfabeto, **7 bits** por posição e **0,000 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 0,000 MB e fluxo de IDs preenchidos de 0,000 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1 vezes, e houve 68 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 844 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 968 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
