# empresas.razao_social

## Tipo e evidências

Nome empresarial. Compare UTF-8 em blocos, front coding e tokens recorrentes de sufixos societários.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 71,476,474 registros, 71,476,468 preenchidos, 6 vazios ou nulos, 66,819,074 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 2 / 34.76 / 150.
- Custo comprimido de referência: **1.014,260 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,791 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 2; não ASCII: 5.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 1; zero inicial em texto com mais de um caractere: 15.
- Comprimentos mais frequentes, em caracteres e ocorrências: 30 → 2014, 31 → 2372, 32 → 2854, 33 → 3081, 34 → 3299, 35 → 3423, 36 → 3188, 37 → 2842, 38 → 2565, 39 → 2196, 40 → 2089, 41 → 1827.
- Distintos amostrais após normalização diagnóstica: 65771 originais, 65771 após trim, 65771 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **26 bits** por preenchido. Com ausência no mesmo alfabeto, **26 bits** por posição e **232,299 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 8,935 MB e fluxo de IDs preenchidos de 232,299 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 5 vezes, e houve 65791 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 1036174 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 1114371 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
