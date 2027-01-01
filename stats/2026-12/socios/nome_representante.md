# socios.nome_representante

## Tipo e evidências

Nome do representante. Teste referência ao nome do sócio apenas em igualdade exata.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 28,823,038 registros, 778,121 preenchidos, 28,044,917 vazios ou nulos, 343,302 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 5 / 24.01 / 60.
- Custo comprimido de referência: **9,769 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,792 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 64132; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 0; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 19 → 86, 20 → 99, 21 → 104, 22 → 131, 23 → 127, 24 → 89, 25 → 93, 26 → 89, 27 → 89, 29 → 58, 30 → 70, 31 → 59.
- Distintos amostrais após normalização diagnóstica: 1623 originais, 1623 após trim, 1623 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **19 bits** por preenchido. Com ausência no mesmo alfabeto, **19 bits** por posição e **68,455 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 3,603 MB e fluxo de IDs preenchidos de 1,848 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 3 vezes, e houve 3261 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 19391 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 26261 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
