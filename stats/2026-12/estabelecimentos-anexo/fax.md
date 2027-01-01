# estabelecimentos-anexo.fax

## Tipo e evidências

Componente telefônico textual. Compare inteiros com largura conhecida, dicionários por região e escape para exceções. Preserve zeros e variantes.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 7,899,842 preenchidos, 66,892,003 vazios ou nulos, 1,352,211 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 6.16 / 8.
- Custo comprimido de referência: **35,208 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 55358; nulos: 0; somente espaços: 0; espaços nas bordas: 1; não ASCII: 0.
- Apenas dígitos ASCII: 10883; alfanuméricos ASCII maiúsculos: 10883; zero inicial em texto com mais de um caractere: 10.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 7663, 6 → 4, 7 → 255, 8 → 2964.
- Distintos amostrais após normalização diagnóstica: 2978 originais, 2978 após trim, 2978 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: 0 × 7663. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **21 bits** por preenchido. Com ausência no mesmo alfabeto, **21 bits** por posição e **196,329 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 20,737 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 7663 vezes, e houve 6160 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 13537 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 26405 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
