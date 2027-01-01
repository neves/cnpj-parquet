# estabelecimentos.data_situacao_especial

## Tipo e evidências

Data textual AAAAMMDD. Compare dias desde uma época, bit packing por bloco e delta a partir de outra data. Guarde formas inválidas em um fluxo de exceções.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 41,899 preenchidos, 74,749,946 vazios ou nulos, 8,523 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 8 / 8.00 / 8.
- Custo comprimido de referência: **0,434 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 66206; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 38; alfanuméricos ASCII maiúsculos: 38; zero inicial em texto com mais de um caractere: 0.
- Comprimentos mais frequentes, em caracteres e ocorrências: 8 → 38.
- Distintos amostrais após normalização diagnóstica: 38 originais, 38 após trim, 38 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **14 bits** por preenchido. Com ausência no mesmo alfabeto, **14 bits** por posição e **130,886 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 0,073 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1 vezes, e houve 77 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 172 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 376 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

### Datas e offsets

Valores preenchidos fora do formato AAAAMMDD válido na amostra: 0.
Entre 1992-05-22 e 2026-10-06, dias desde o mínimo exigem 14 bits na faixa amostral, mais época no cabeçalho e escape.
Referência data_inicio_atividade: 38 pares, deltas de 545 a 20655 dias, 15 bits para a faixa deslocada, 0 negativos, 0 iguais a zero e 0 entre 0 e 255 dias.
Fallback absoluto para 0 datas válidas sem referência válida na amostra.
Compare faixa fixa, ZigZag com varint e byte com escape. Inclua o seletor de modo e as datas absolutas no custo total. Uma referência entre tabelas pode usar a data da matriz por raiz, após medir cobertura e ambiguidade.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
