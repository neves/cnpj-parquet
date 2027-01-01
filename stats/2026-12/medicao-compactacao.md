# Medição de compactação

Os dicionários foram materializados com os valores preenchidos distintos, em ordem, como um Parquet de uma coluna com Zstd. O tamanho medido inclui o cabeçalho e o rodapé do dicionário. A posição do valor dá o ID. Os fluxos de IDs abaixo têm tamanho calculado a partir da largura fixa, sem compressão adicional.

O modo denso reserva um código para ausência quando necessário. O modo esparso grava um bitmap bruto e empacota IDs apenas dos preenchidos. Para colunas sem vazios, os dois modos têm o mesmo custo. A tabela exclui índices extras e considera o vazio literal e o nulo equivalentes para os Parquets desta competência.

| Tabela | Coluna | Parquet MB | Dicionário MB | IDs densos MB | Saldo denso MB | Saldo esparso MB |
|---|---|---:|---:|---:|---:|---:|
| cnaes | descricao | 0,021 | 0,020 | 0,002 | -0,001 | -0,001 |
| cnaes | codigo | 0,005 | 0,004 | 0,002 | -0,000 | -0,000 |
| empresas | razao_social | 1.014,260 | 756,166 | 232,299 | 25,796 | 16,861 |
| estabelecimentos | telefone_1 | 286,552 | 43,316 | 233,725 | 9,512 | 38,479 |
| estabelecimentos | nome_fantasia | 256,008 | 121,878 | 233,725 | -99,595 | 40,828 |
| estabelecimentos-anexo | correio_eletronico | 527,593 | 276,432 | 243,073 | 8,088 | 69,603 |
| estabelecimentos-anexo | logradouro | 498,339 | 39,201 | 215,027 | 244,112 | 244,112 |
| estabelecimentos-anexo | cnae_fiscal_secundaria | 291,846 | 103,113 | 224,376 | -35,642 | 72,801 |
| estabelecimentos-anexo | bairro | 218,673 | 6,927 | 196,329 | 15,418 | 15,418 |
| motivos | descricao | 0,001 | 0,001 | 0,000 | -0,000 | -0,000 |
| motivos | codigo | 0,000 | 0,000 | 0,000 | -0,000 | -0,000 |
| municipios | descricao | 0,041 | 0,030 | 0,009 | 0,002 | 0,002 |
| municipios | codigo | 0,012 | 0,004 | 0,009 | -0,001 | -0,001 |
| naturezas | descricao | 0,001 | 0,001 | 0,000 | -0,000 | -0,000 |
| naturezas | codigo | 0,000 | 0,000 | 0,000 | -0,000 | -0,000 |
| paises | descricao | 0,003 | 0,002 | 0,000 | -0,000 | -0,000 |
| paises | codigo | 0,001 | 0,001 | 0,000 | -0,000 | -0,000 |
| qualificacoes | descricao | 0,001 | 0,001 | 0,000 | -0,000 | -0,000 |
| qualificacoes | codigo | 0,000 | 0,000 | 0,000 | -0,000 | -0,000 |
| socios | nome_socio | 297,201 | 124,672 | 86,469 | 86,061 | 82,463 |
| socios | cnpj_basico | 91,169 | 43,961 | 90,072 | -42,864 | -42,864 |

Saldo positivo em 7 colunas no modo denso e em 9 colunas escolhendo o melhor dos dois modos. A soma dos saldos positivos é 593,099 MB.

## Unificar estabelecimentos

- Os dois arquivos somam 3.467.884.476 bytes (3.467,884 MB). Para caber abaixo de 2 GiB, é preciso retirar 1.320,401 MB.
- O DV derivável retira 18,899 MB. As substituições de dicionário favoráveis deste teste retiram 481,241 MB. O modelo conservador de CEP acrescenta 45,906 MB de economia.
- O cenário fica em 2.921,837 MB e ainda excede o teto em 774,354 MB, antes dos metadados novos. Mantém os demais chunks no orçamento pelo custo comprimido atual.
- Um contêiner próprio com offsets para as duas partes sincronizadas já produz um único arquivo de aproximadamente 3,47 GB. Para demonstrar menos de 2 GiB, é preciso medir os fluxos completos, em especial os textos de endereço e contato, IDs comprimidos por bloco, dicionários locais, prefixos e dependências entre colunas. O orçamento acima não estabelece um limite inferior para outros codecs.

## Bitmap

Teste integral sobre 74.791.845 linhas e 571 blocos. As oito flags de presença são complemento, telefone_2, situacao_especial, pais, correio_eletronico, fax, cnae_fiscal_secundaria, bairro.

| Representação das mesmas flags | MB |
|---|---:|
| Bitplanes sem compressão | 74,792 |
| Oito bitplanes comprimidos separadamente com Zstd | 32,981 |
| Oito bitplanes concatenados, um frame Zstd por bloco | 34,528 |
| Máscara de oito bits por linha, um frame Zstd por bloco | 32,079 |

Agrupar flags usa os mesmos bits antes da compressão. A disposição muda o que o compressor consegue aproveitar e o custo para ler uma flag isolada. Esses valores medem presença, não substituem os fluxos com os valores preenchidos. Um bitmap já contabilizado no modo esparso não deve ser descontado novamente da projeção da união.
UF, situação cadastral, motivo e matriz/filial juntos precisam de 5 + 3 + 6 + 1 = 15 bits por linha. São 140,235 MB empacotados sem compressão, ante 82,050 MB nos chunks atuais. Para valer a pena, comprima a palavra ou os planos em mais de 41.5% e inclua o custo do índice. Para flags raras, compare listas de posições e RLE.
