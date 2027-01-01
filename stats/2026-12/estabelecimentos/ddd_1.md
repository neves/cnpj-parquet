# estabelecimentos.ddd_1

## Tipo e evidências

Componente telefônico textual. Compare inteiros com largura conhecida, dicionários por região e escape para exceções. Preserve zeros e variantes.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 62,530,706 preenchidos, 12,261,139 vazios ou nulos, 1,752 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 1.98 / 4.
- Custo comprimido de referência: **54,518 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 14207; nulos: 0; somente espaços: 0; espaços nas bordas: 3; não ASCII: 0.
- Apenas dígitos ASCII: 52034; alfanuméricos ASCII maiúsculos: 52034; zero inicial em texto com mais de um caractere: 529.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 7767, 2 → 43764, 3 → 359, 4 → 147.
- Distintos amostrais após normalização diagnóstica: 159 originais, 157 após trim, 157 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: 0 × 7765. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **11 bits** por preenchido. Com ausência no mesmo alfabeto, **11 bits** por posição e **102,839 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 85,980 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 7765 vezes, e houve 46955 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 48684 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 58435 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
