# municipios.codigo

## Tipo e evidências

Chave do catálogo municipios. Compare largura decimal, faixa observada, posição densa e delta dos códigos ordenados. Preserve o código original e versione os IDs.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 5,572 registros, 5,572 preenchidos, 0 vazios ou nulos, 5,572 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 4 / 4.00 / 4.
- Custo comprimido de referência: **0,012 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 5,572 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 5572; alfanuméricos ASCII maiúsculos: 5572; zero inicial em texto com mais de um caractere: 998.
- Comprimentos mais frequentes, em caracteres e ocorrências: 4 → 5572.
- Distintos amostrais após normalização diagnóstica: 5572 originais, 5572 após trim, 5572 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **13 bits** por preenchido. Com ausência no mesmo alfabeto, **13 bits** por posição e **0,009 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 0,001 MB e fluxo de IDs preenchidos de 0,009 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 1 vezes, e houve 5572 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 3916 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 18869 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
