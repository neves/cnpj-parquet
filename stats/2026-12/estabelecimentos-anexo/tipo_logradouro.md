# estabelecimentos-anexo.tipo_logradouro

## Tipo e evidências

Tipo do logradouro. Use dicionário de termos preservando grafias e abreviações.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 73,864,571 preenchidos, 927,274 vazios ou nulos, 400 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 4.31 / 20.
- Custo comprimido de referência: **25,770 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 1057; nulos: 0; somente espaços: 0; espaços nas bordas: 13; não ASCII: 258.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 63311; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 3 → 44693, 4 → 366, 5 → 1521, 6 → 973, 7 → 15844, 8 → 1100, 10 → 207, 11 → 266, 12 → 54, 13 → 41, 15 → 16, 17 → 42.
- Distintos amostrais após normalização diagnóstica: 176 originais, 173 após trim, 173 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **9 bits** por preenchido. Com ausência no mesmo alfabeto, **9 bits** por posição e **84,141 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 83,098 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 44635 vezes, e houve 32983 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 52887 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 33743 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
