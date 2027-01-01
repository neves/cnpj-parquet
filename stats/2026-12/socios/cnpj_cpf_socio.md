# socios.cnpj_cpf_socio

## Tipo e evidências

Documento do sócio. Use variantes para documento completo, máscara e demais literais. Guarde os dígitos visíveis e o molde quando confirmado.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 28,823,038 registros, 28,810,239 preenchidos, 12,799 vazios ou nulos, 1,328,674 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 8 / 10.92 / 11.
- Custo comprimido de referência: **139,766 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,792 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 44; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 1617; alfanuméricos ASCII maiúsculos: 1617; zero inicial em texto com mais de um caractere: 386.
- Comprimentos mais frequentes, em caracteres e ocorrências: 8 → 1617, 11 → 64131.
- Distintos amostrais após normalização diagnóstica: 62338 originais, 62338 após trim, 62338 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **21 bits** por preenchido. Com ausência no mesmo alfabeto, **21 bits** por posição e **75,660 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 3,603 MB e fluxo de IDs preenchidos de 75,627 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 8 vezes, e houve 65785 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 238533 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 363616 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
