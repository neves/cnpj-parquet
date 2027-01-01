# estabelecimentos.nome_fantasia

## Tipo e evidências

Nome comercial. Teste referência à razão social em igualdade exata por raiz, com escape literal.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 26,864,797 preenchidos, 47,927,048 vazios ou nulos, 16,934,910 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 18.71 / 55.
- Custo comprimido de referência: **256,008 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 43585; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 2559; zero inicial em texto com mais de um caractere: 1.
- Comprimentos mais frequentes, em caracteres e ocorrências: 9 → 821, 10 → 862, 11 → 997, 12 → 1083, 13 → 1177, 14 → 1225, 15 → 1240, 16 → 1198, 17 → 1144, 18 → 1089, 19 → 950, 20 → 817.
- Distintos amostrais após normalização diagnóstica: 22186 originais, 22186 após trim, 22186 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: - × 1. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **25 bits** por preenchido. Com ausência no mesmo alfabeto, **25 bits** por posição e **233,725 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 83,952 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 14 vezes, e houve 34912 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 223051 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 271959 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
