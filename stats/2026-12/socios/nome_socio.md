# socios.nome_socio

## Tipo e evidências

Nome do sócio. Teste dicionário de nomes e tokens sem tratar nomes iguais como identidade.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 28,823,038 registros, 28,821,263 preenchidos, 1,775 vazios ou nulos, 16,391,720 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 24.79 / 149.
- Custo comprimido de referência: **297,201 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,792 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 5; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 1; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 19 → 2856, 20 → 3710, 21 → 4515, 22 → 4868, 23 → 4942, 24 → 4706, 25 → 4282, 26 → 3714, 27 → 3261, 28 → 2974, 29 → 2629, 30 → 2442.
- Distintos amostrais após normalização diagnóstica: 65127 originais, 65127 após trim, 65127 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **24 bits** por preenchido. Com ausência no mesmo alfabeto, **24 bits** por posição e **86,469 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 3,603 MB e fluxo de IDs preenchidos de 86,464 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 8 vezes, e houve 65785 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 726002 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 787156 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
