# estabelecimentos.cep

## Tipo e evidências

CEP textual. Oito dígitos cabem em 27 bits. Compare prefixos por região, dicionário e exceções de largura. Verifique se CEP→município é funcional.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,622,580 preenchidos, 169,265 vazios ou nulos, 1,290,405 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 1 / 8.00 / 8.
- Custo comprimido de referência: **288,690 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 286; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 65958; alfanuméricos ASCII maiúsculos: 65958; zero inicial em texto com mais de um caractere: 8096.
- Comprimentos mais frequentes, em caracteres e ocorrências: 7 → 75, 8 → 65883.
- Distintos amostrais após normalização diagnóstica: 41918 originais, 41918 após trim, 41918 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **21 bits** por preenchido. Com ausência no mesmo alfabeto, **21 bits** por posição e **196,329 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 195,884 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 78 vezes, e houve 65594 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 250479 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 310995 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
