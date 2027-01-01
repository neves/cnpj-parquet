# simples.data_exclusao_simples

## Tipo e evidências

Data textual AAAAMMDD. Compare dias desde uma época, bit packing por bloco e delta a partir de outra data. Guarde formas inválidas em um fluxo de exceções.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 51,708,439 registros, 51,708,439 preenchidos, 0 vazios ou nulos, 7,014 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 8 / 8.00 / 8.
- Custo comprimido de referência: **51,186 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,603 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65603; alfanuméricos ASCII maiúsculos: 65603; zero inicial em texto com mais de um caractere: 29176.
- Comprimentos mais frequentes, em caracteres e ocorrências: 8 → 65603.
- Distintos amostrais após normalização diagnóstica: 5025 originais, 5025 após trim, 5025 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **13 bits** por preenchido. Com ausência no mesmo alfabeto, **13 bits** por posição e **84,026 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 6,464 MB e fluxo de IDs preenchidos de 84,026 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 29176 vezes, e houve 50444 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 128694 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 98968 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

### Datas e offsets

Valores preenchidos fora do formato AAAAMMDD válido na amostra: 29176.
Entre 2007-07-01 e 2026-12-31, dias desde o mínimo exigem 13 bits na faixa amostral, mais época no cabeçalho e escape.
Referência data_opcao_simples: 36427 pares, deltas de 0 a 7123 dias, 13 bits para a faixa deslocada, 0 negativos, 397 iguais a zero e 6586 entre 0 e 255 dias.
Fallback absoluto para 0 datas válidas sem referência válida na amostra.
Compare faixa fixa, ZigZag com varint e byte com escape. Inclua o seletor de modo e as datas absolutas no custo total. Uma referência entre tabelas pode usar a data da matriz por raiz, após medir cobertura e ambiguidade.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
