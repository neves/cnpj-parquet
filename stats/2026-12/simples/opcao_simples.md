# simples.opcao_simples

## Tipo e evidências

Indicador do Simples. N pode significar não e deve ser distinguido de ausência.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 51,708,439 registros, 51,708,439 preenchidos, 0 vazios ou nulos, 2 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 1.00 / 1.
- Custo comprimido de referência: **6,586 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,603 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 0; alfanuméricos ASCII maiúsculos: 65603; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 1 → 65603.
- Distintos amostrais após normalização diagnóstica: 2 originais, 2 após trim, 2 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: N × 35321. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **1 bits** por preenchido. Com ausência no mesmo alfabeto, **1 bits** por posição e **6,464 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 6,464 MB e fluxo de IDs preenchidos de 6,464 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 35321 vezes, e houve 29795 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 21361 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 21076 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
