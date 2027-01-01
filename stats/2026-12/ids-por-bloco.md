# IDs comprimidos por bloco

Medição integral com blocos de até 131.072 linhas e Zstd nível 6. O dicionário global é um Parquet ordenado com valores distintos e ID zero para ausência. O modo local reinicia o dicionário a cada bloco e comprime comprimentos e texto UTF-8. Os custos incluem um índice de blocos estimado. O experimento mede os fluxos, sem gravar o contêiner final.

| Tabela | Coluna | Original MB | Dicionário global MB | IDs globais MB | Modo global | Local total MB | Economia MB |
|---|---|---:|---:|---:|---|---:|---:|
| estabelecimentos | cep | 288,690 | 2,918 | 192,225 | planos | 275,883 | 93,547 |
| estabelecimentos | nome_fantasia | 256,008 | 121,878 | 109,569 | inteiros | 247,170 | 24,561 |
| estabelecimentos | telefone_1 | 286,552 | 43,316 | 211,183 | planos | 268,711 | 32,054 |
| estabelecimentos-anexo | logradouro | 498,339 | 39,201 | 214,054 | planos | 432,948 | 245,084 |
| estabelecimentos-anexo | bairro | 218,673 | 6,927 | 169,721 | inteiros | 206,474 | 42,025 |
| estabelecimentos-anexo | cnae_fiscal_secundaria | 291,846 | 103,113 | 117,289 | inteiros | 270,236 | 71,444 |
| estabelecimentos-anexo | correio_eletronico | 527,593 | 276,432 | 197,076 | inteiros | 509,064 | 54,086 |

Os dois Parquets somam 3.467,884 MB. A melhor representação medida economiza 562,802 MB nas sete colunas testadas. Eliminar o DV economiza outros 18,899 MB. Mantendo os demais fluxos no custo atual, o total projetado é **2.886,183 MB** antes do cabeçalho do contêiner.

O total ainda excede o teto de 2 GiB em **738,699 MB**.

Escolhendo por coluna também o melhor modo fixo da medição anterior, a projeção é **2.846,617 MB**, com saldo de **-699,133 MB** em relação ao teto.

Com os demais fluxos inalterados e mantendo todos os dicionários globais medidos, o orçamento disponível para os sete fluxos de IDs e seus índices é de **472,417 MB**.

O resultado descreve as representações testadas. Outros esquemas podem aproveitar prefixos, dependências entre colunas e repetição entre blocos de maneiras diferentes.
