# estabelecimentos.cnpj_ordem

## Tipo e evidências

Ordem do estabelecimento. Quatro dígitos cabem em 14 bits; quatro símbolos em base 36, em 21 bits. Teste delta com reset por raiz e ordem dominante implícita com escape.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,791,845 preenchidos, 0 vazios ou nulos, 9,999 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 4 / 4.00 / 4.
- Custo comprimido de referência: **4,615 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 66244; alfanuméricos ASCII maiúsculos: 66244; zero inicial em texto com mais de um caractere: 65812.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 66244.
- Distintos amostrais após normalização diagnóstica: 699 originais, 699 após trim, 699 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **14 bits** por preenchido. Com ausência no mesmo alfabeto, **14 bits** por posição e **130,886 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 130,886 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 62779 vezes, e houve 5597 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 8343 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 9877 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
