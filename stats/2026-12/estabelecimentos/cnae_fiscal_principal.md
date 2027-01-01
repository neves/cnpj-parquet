# estabelecimentos.cnae_fiscal_principal

## Tipo e evidências

Chave candidata para cnaes.codigo. Valide cobertura por anti-join e preserve códigos órfãos com escape. IDs estáveis permitem compartilhar o catálogo.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,791,845 preenchidos, 0 vazios ou nulos, 1,343 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 7 / 7.00 / 7.
- Custo comprimido de referência: **85,272 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 66244; alfanuméricos ASCII maiúsculos: 66244; zero inicial em texto com mais de um caractere: 812.
- Comprimentos mais frequentes, em caracteres e ocorrências: 7 → 66244.
- Distintos amostrais após normalização diagnóstica: 995 originais, 995 após trim, 995 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **11 bits** por preenchido. Com ausência no mesmo alfabeto, **11 bits** por posição e **102,839 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 102,839 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 7823 vezes, e houve 56336 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 113925 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 91482 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
