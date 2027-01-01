# estabelecimentos-anexo.ddd_fax

## Tipo e evidências

Componente telefônico textual. Compare inteiros com largura conhecida, dicionários por região e escape para exceções. Preserve zeros e variantes.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 7,899,963 preenchidos, 66,891,882 vazios ou nulos, 1,614 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 1.81 / 4.
- Custo comprimido de referência: **10,948 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 55351; nulos: 0; somente espaços: 0; espaços nas bordas: 1; não ASCII: 0.
- Apenas dígitos ASCII: 10892; alfanuméricos ASCII maiúsculos: 10892; zero inicial em texto com mais de um caractere: 232.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 7662, 2 → 3006, 3 → 207, 4 → 18.
- Distintos amostrais após normalização diagnóstica: 130 originais, 129 após trim, 129 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: 0 × 7662. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **11 bits** por preenchido. Com ausência no mesmo alfabeto, **11 bits** por posição e **102,839 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 10,862 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 7662 vezes, e houve 6123 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 4373 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 9278 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
