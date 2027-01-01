# simples.cnpj_basico

## Tipo e evidências

Raiz do CNPJ. Oito dígitos cabem em 27 bits com restauração dos zeros; oito símbolos em base 36, em 42 bits. Teste deltas e agrupe filiais por raiz para armazenar a raiz uma vez.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 51,708,439 registros, 51,708,439 preenchidos, 0 vazios ou nulos, 51,708,439 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 8 / 8.00 / 8.
- Custo comprimido de referência: **132,263 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,603 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65603; alfanuméricos ASCII maiúsculos: 65603; zero inicial em texto com mais de um caractere: 8192.
- Comprimentos mais frequentes, em caracteres e ocorrências: 8 → 65603.
- Distintos amostrais após normalização diagnóstica: 65603 originais, 65603 após trim, 65603 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **26 bits** por preenchido. Com ausência no mesmo alfabeto, **26 bits** por posição e **168,052 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 6,464 MB e fluxo de IDs preenchidos de 168,052 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1 vezes, e houve 65603 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 218557 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 375987 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
