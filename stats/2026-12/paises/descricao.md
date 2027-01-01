# paises.descricao

## Tipo e evidências

Rótulo UTF-8 do catálogo paises. Compartilhe descrições idênticas por referência sem fundir códigos. Compare front coding com Zstd.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 255 registros, 255 preenchidos, 0 vazios ou nulos, 254 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 3 / 12.35 / 40.
- Custo comprimido de referência: **0,003 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 255 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 11.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 146; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 8, 5 → 25, 6 → 28, 7 → 32, 8 → 25, 9 → 19, 10 → 10, 11 → 7, 12 → 6, 14 → 10, 19 → 7, 21 → 10.
- Distintos amostrais após normalização diagnóstica: 254 originais, 254 após trim, 254 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **8 bits** por preenchido. Com ausência no mesmo alfabeto, **8 bits** por posição e **0,000 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 0,000 MB e fluxo de IDs preenchidos de 0,000 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 2 vezes, e houve 255 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 2243 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 2839 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
