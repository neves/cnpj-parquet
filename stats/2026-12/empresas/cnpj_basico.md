# empresas.cnpj_basico

## Tipo e evidências

Raiz do CNPJ. Oito dígitos cabem em 27 bits com restauração dos zeros; oito símbolos em base 36, em 42 bits. Teste deltas e agrupe filiais por raiz para armazenar a raiz uma vez.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 71,476,474 registros, 71,476,474 preenchidos, 0 vazios ou nulos, 71,476,473 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 8 / 8.00 / 8.
- Custo comprimido de referência: **141,446 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,791 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65791; alfanuméricos ASCII maiúsculos: 65791; zero inicial em texto com mais de um caractere: 8192.
- Comprimentos mais frequentes, em caracteres e ocorrências: 8 → 65791.
- Distintos amostrais após normalização diagnóstica: 65791 originais, 65791 após trim, 65791 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **27 bits** por preenchido. Com ausência no mesmo alfabeto, **27 bits** por posição e **241,233 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 8,935 MB e fluxo de IDs preenchidos de 241,233 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1 vezes, e houve 65791 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 126696 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 285115 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
