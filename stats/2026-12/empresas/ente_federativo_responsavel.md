# empresas.ente_federativo_responsavel

## Tipo e evidências

Ente federativo. Teste dicionário e presença condicionada à natureza jurídica.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 71,476,474 registros, 74,992 preenchidos, 71,401,482 vazios ou nulos, 5,597 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 4 / 15.56 / 37.
- Custo comprimido de referência: **1,198 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,791 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 65721; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 3.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 2; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 5 → 3, 11 → 8, 12 → 11, 13 → 6, 14 → 4, 15 → 2, 16 → 8, 17 → 5, 18 → 4, 20 → 6, 21 → 2, 22 → 2.
- Distintos amostrais após normalização diagnóstica: 65 originais, 65 após trim, 65 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **13 bits** por preenchido. Com ausência no mesmo alfabeto, **13 bits** por posição e **116,149 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 8,935 MB e fluxo de IDs preenchidos de 0,122 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 3 vezes, e houve 140 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 721 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 1071 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
