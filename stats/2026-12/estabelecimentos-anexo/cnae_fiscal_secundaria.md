# estabelecimentos-anexo.cnae_fiscal_secundaria

## Tipo e evidências

Lista de CNAEs. Compare listas de IDs do catálogo com contagem varint e dicionário de listas recorrentes. Preserve ordem, duplicatas e separadores.

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 35,527,949 preenchidos, 39,263,896 vazios ou nulos, 8,792,703 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 7 / 28.07 / 791.
- Custo comprimido de referência: **291,846 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 39173; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 9976; alfanuméricos ASCII maiúsculos: 9976; zero inicial em texto com mais de um caractere: 629.
- Comprimentos mais frequentes, em caracteres e ocorrências: 7 → 9976, 15 → 5449, 23 → 3364, 31 → 2134, 39 → 1470, 47 → 972, 55 → 854, 63 → 524, 71 → 412, 79 → 331, 87 → 268, 103 → 241.
- Distintos amostrais após normalização diagnóstica: 14064 originais, 14064 após trim, 14064 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **24 bits** por preenchido. Com ausência no mesmo alfabeto, **24 bits** por posição e **224,376 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 106,584 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 391 vezes, e houve 39816 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 228757 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 233524 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

Na amostra: 97862 itens, até 99 por linha, 0 listas com repetição e 0 itens fora do padrão de sete dígitos.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
