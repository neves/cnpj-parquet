# simples.data_opcao_mei

## Tipo e evidências

Data textual AAAAMMDD. Compare dias desde uma época, bit packing por bloco e delta a partir de outra data. Guarde formas inválidas em um fluxo de exceções.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 51,708,439 registros, 51,708,439 preenchidos, 0 vazios ou nulos, 6,300 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 8 / 8.00 / 8.
- Custo comprimido de referência: **10,994 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 65,603 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65603; alfanuméricos ASCII maiúsculos: 65603; zero inicial em texto com mais de um caractere: 23189.
- Comprimentos mais frequentes, em caracteres e ocorrências: 8 → 65603.
- Distintos amostrais após normalização diagnóstica: 140 originais, 140 após trim, 140 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **13 bits** por preenchido. Com ausência no mesmo alfabeto, **13 bits** por posição e **84,026 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 6,464 MB e fluxo de IDs preenchidos de 84,026 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 23189 vezes, e houve 18698 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 38890 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 18437 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

### Datas e offsets

Valores preenchidos fora do formato AAAAMMDD válido na amostra: 23189.
Entre 2009-07-01 e 2026-01-01, dias desde o mínimo exigem 13 bits na faixa amostral, mais época no cabeçalho e escape.
Referência data_opcao_simples: 42414 pares, deltas de -5291 a 6759 dias, 14 bits para a faixa deslocada, 434 negativos, 40965 iguais a zero e 40986 entre 0 e 255 dias.
Fallback absoluto para 0 datas válidas sem referência válida na amostra.
Compare faixa fixa, ZigZag com varint e byte com escape. Inclua o seletor de modo e as datas absolutas no custo total. Uma referência entre tabelas pode usar a data da matriz por raiz, após medir cobertura e ambiguidade.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
