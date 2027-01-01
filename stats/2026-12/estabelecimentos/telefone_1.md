# estabelecimentos.telefone_1

## Tipo e evidências

Componente telefônico textual. Compare inteiros com largura conhecida, dicionários por região e escape para exceções. Preserve zeros e variantes.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 62,530,765 preenchidos, 12,261,080 vazios ou nulos, 21,725,576 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 7.68 / 8.
- Custo comprimido de referência: **286,552 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 14208; nulos: 0; somente espaços: 0; espaços nas bordas: 1; não ASCII: 0.
- Apenas dígitos ASCII: 52034; alfanuméricos ASCII maiúsculos: 52034; zero inicial em texto com mais de um caractere: 197.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 7856, 2 → 1, 4 → 1, 6 → 7, 7 → 453, 8 → 43718.
- Distintos amostrais após normalização diagnóstica: 42686 originais, 42686 após trim, 42686 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: 0 × 7856. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **25 bits** por preenchido. Com ausência no mesmo alfabeto, **25 bits** por posição e **233,725 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 195,409 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 7856 vezes, e houve 49106 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 190624 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 286805 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
