# Aprendizados de compactação do CNPJ

Veja também o [guia de chaves, MEI, endereços e estabilidade mensal](../conhecimento/README.md).

## Decisão

Manter o cadastro e o anexo de estabelecimentos como dois Parquets alinhados por linha no GitHub Release. Preservar os campos e tipos atuais, incluindo logradouro, CEP, UF, município, e-mail e dígito verificador. O protótipo que reunia cadastro e anexo, substituía o texto por `logradouro_id` e distribuía um catálogo separado aumentou o tamanho total e encareceu a busca que precisa do texto. A meta continua sendo reduzir o Parquet mensal preservando os valores e a velocidade de busca por CNPJ.

## Protótipo do catálogo de logradouros

| Configuração | Tamanho total | Diferença frente à publicação |
|---|---:|---:|
| Cadastro e anexo publicados | 3.467,884 MB | Referência |
| Cadastro e anexo reunidos, com IDs, mais catálogo | 3.505,823 MB | +37,939 MB |
| Cadastro publicado, anexo com IDs e catálogo | 3.305,022 MB | −162,862 MB |

No protótipo reunido, `estabelecimentos.parquet` ficou com 3.453,771 MB e `logradouros.parquet` com 52,052 MB. O catálogo tem 5.401.418 valores e reconstituiu exatamente o logradouro nas 74.791.845 linhas. No teste de coluna isolada com o mesmo escritor, a economia foi de 177,742 MB. O tamanho da distribuição depende de como os demais campos são regravados, além da economia na própria coluna.

Foram feitas 100 buscas pontuais locais por CNPJ, com a ordem dos modos embaralhada e o índice de grupos já montado.

| Consulta | Mediana | P95 |
|---|---:|---:|
| Recuperar logradouro nos Parquets publicados | 9,01 ms | 15,14 ms |
| Recuperar apenas o ID no protótipo reunido | 7,34 ms | 12,13 ms |
| Recuperar o texto consultando o catálogo | 14,35 ms | 20,93 ms |

A preparação do índice levou 3,70 s no original, que exigiu ler os limites de CNPJ, e 9,44 ms no protótipo, que disponibilizou os limites nos metadados. O teste de tempo cobre o protótipo reunido. Para a variante de três arquivos, foi medido o tamanho. [Script do protótipo](../../analises/prototipo_endereco.py)

## E-mail e granularidade do endereço

- **E-mail.** Separar a parte local e o domínio reduziu o tamanho de 570,355 MB para 553,539 MB, um ganho de 16,816 MB (2,95%), usando o mesmo escritor e as mesmas opções. A reconstrução literal foi verificada linha a linha. Houve 52.963.132 valores separáveis, com 1.421.329 domínios distintos. Os casos restantes ficaram no campo de fallback com o texto original. A separação foi avaliada como variante independente.
- **Endereço completo.** Em 66.244 linhas alinhadas, a chave de via (UF, município, tipo e logradouro) teve 58.092 combinações distintas. Com bairro e CEP, foram 61.844. Com número, 65.122. Com complemento, 65.595. Quanto mais granular a chave, menor foi a repetição observada. São números amostrais, sem extrapolação de cardinalidade para o arquivo inteiro.
- **Catálogos oficiais.** Município, CNAE, país e motivo já usam a relação entre código no estabelecimento e descrição em catálogo. Os IDs de um novo catálogo exigiriam remapeamento ou uma chave explícita e uma consulta adicional para recuperar texto.

## Outras medições

- **Dicionários.** Das 21 colunas medidas, sete tiveram saldo positivo com IDs densos. Nove tiveram saldo positivo ao escolher entre IDs densos e IDs só dos preenchidos acompanhados de bitmap. Os saldos positivos somaram 593,099 MB no conjunto das tabelas analisadas, antes de índices adicionais. [Medição de compactação](medicao-compactacao.md)
- **IDs comprimidos por bloco.** Em sete colunas de estabelecimentos, o dicionário global ganhou do local em todos os testes e a economia somou 562,802 MB. Combinando esses resultados com as variantes anteriores e a derivação de `cnpj_dv`, o arquivo único experimental ficou projetado em 2.846,617 MB, ainda 699,133 MB acima de 2 GiB. Essa era uma projeção de codificação própria, distinta do Parquet materializado no protótipo de logradouro. [IDs por bloco](ids-por-bloco.md)
- **Bitmaps.** Para oito flags de presença, a máscara por linha ocupou 32,079 MB, contra 32,981 MB para planos comprimidos separadamente e 34,528 MB para planos concatenados. A economia frente aos planos separados foi de 0,902 MB. A comparação vale para as flags medidas e exclui o fluxo dos valores preenchidos. [Medição de bitmaps](medicao-compactacao.md#bitmap)
- **Dígito verificador.** A derivação de `cnpj_dv` coincidiu com o dado original em todas as 74.791.845 linhas. A coluna ocupa 18,899 MB no Parquet publicado. Omiti-la muda o esquema e exige reconstrução na leitura. [Dossiê do dígito verificador](estabelecimentos/cnpj_dv.md)
- **Datas.** Na amostra, o delta de situação cadastral a partir do início da atividade exigiu 15 bits na faixa observada, ante 16 bits para a data absoluta. Em 29.951 de 66.244 pares, o delta coube em um byte. A economia líquida depende do seletor de representação e dos casos de fallback para referência ausente ou inválida. [Dossiê de data cadastral](estabelecimentos/data_situacao_cadastral.md)
- **Normalização.** Espaços, diferenças de caixa e marcadores de ausência devem passar por validação de domínio. `N` pode ser uma resposta negativa, e `0`, um código válido. Para reproduzir o texto original, a codificação precisa guardar a variante ou um escape. Os dossiês registram candidatos e distinguem varredura integral de perfil amostral. [Dossiês de estabelecimentos](estabelecimentos/)

## Direção para o Parquet mensal

Priorizar experimentos com codificação nativa por coluna, nível de Zstd e tamanho do grupo, preservando esquema, valores e ordem por CNPJ. Medir tamanho total, escrita, busca pontual, busca por faixa e projeção de poucas colunas. Enviar ao workflow mensal somente configurações validadas que reduzam o tamanho com o desempenho de consulta aceitável. A meta de um arquivo abaixo de 2 GiB ainda não foi atingida.

## CEP como chave de UF, município e endereço

O teste integral cruzou os dois Parquets pela posição de cada linha. Dos 74.791.845 registros, 169.265 têm CEP vazio, 84.998 têm CEP preenchido fora do formato de oito dígitos e 3.729 têm `00000000`. O recorte sintático de oito dígitos sem esse marcador reúne 1.264.338 CEPs e 74.533.853 linhas. O formato sintático não confirma que o código foi atribuído pelos Correios.

| Dependência no recorte sintático | Chaves com conflito | Linhas nessas chaves |
|---|---:|---:|
| CEP → UF | 114 | 288.725 |
| CEP → município | 744 | 1.947.721 |
| (CEP, UF) → município | 647 | 1.743.278 |
| CEP → bairro | 531.098 | 64.574.776 |
| CEP → logradouro | 612.902 | 66.777.360 |
| (CEP, UF, município) → bairro | 531.108 | 64.571.625 |
| (CEP, UF, município) → logradouro | 612.974 | 66.775.248 |

Acrescentar a UF reduz em 204.443 as linhas em chaves ambíguas para município. A UF sozinha tem mais de um município em 26 das 28 categorias observadas no cadastro completo. Contamos todas as linhas de uma chave conflitante, mesmo as que coincidem com seu valor mais frequente. Por exemplo, o CEP `28800000` aparece com UF `ES` e `RJ` no cadastro.

Um catálogo por CEP merece um teste para **UF e município**, com escape que preserve o par original em casos de conflito ou CEP fora do recorte. Por uma estimativa conservadora, pelo menos 72.297.407 linhas têm CEP do recorte e chave sem conflito para os dois campos. O número real pode ser maior porque uma mesma linha pode entrar nas duas contagens de conflito. Esse limite é de cobertura, sem estimativa de MB. O protótipo deve medir o catálogo e o fluxo de exceções, além do impacto sobre filtros diretos por UF e município.

Bairro e logradouro mantêm conflitos em grande parte das linhas mesmo após acrescentar UF e município à chave. Para reconstrução exata, a análise favorece manter os textos ou testar dicionários condicionais com IDs de variantes. [Script da análise](../../analises/analisar_cep.py) · [Resultados integrais](cache/cep-dependencias.json)

### Protótipo materializado de CEP

O catálogo guarda o par UF/município mais frequente de cada CEP elegível. O Parquet de exceções guarda a posição original da linha, a UF e o município quando falta uma entrada no catálogo ou quando o par difere do padrão. Essa posição começa em zero e depende da ordem da competência.

| Componente | Tamanho |
|---|---:|
| UF e município nos chunks publicados | 154,332 MB |
| UF e município no controle regravado com Zstd nível 5 | 151,653 MB |
| Catálogo de 1.264.338 CEPs | 2,566 MB |
| Exceções | 0,973 MB |
| Catálogo mais exceções | 3,539 MB |

A economia foi de **150,794 MB** frente aos chunks publicados (**97,7%** dessas duas colunas) e **148,114 MB** frente ao controle regravado. O CEP original fica no estabelecimento. O protótipo reconstruiu UF e município em **74.791.845 linhas, sem divergências**. Das 264.838 exceções, 257.992 não tinham entrada no catálogo e 6.846 tinham CEP catalogado com outro par.

Mantendo o custo dos demais chunks, a distribuição passaria de 3.467,884 MB para aproximadamente **3.317,091 MB**. Essa é uma projeção de substituição das duas colunas. Os arquivos materializados são o catálogo e as exceções. O teste não mediu novos tempos de filtro direto por UF ou município. [Script do protótipo](../../analises/prototipo_cep.py) · [Medições](cache/cep-prototipo.json)


## Empacotamento para o GitHub Release

Os Parquets originais somam 3.467.884.476 bytes. Empacotar os dois em TAR e recomprimir com Zstd produziu 3.449.538.752 bytes no nível 3 e 3.446.928.870 bytes no nível 10. O melhor teste economizou 20.955.606 bytes (0,6%) e ficou 1.299.445.223 bytes acima do maior tamanho permitido por asset. Os arquivos já usam Zstd internamente. [Limite de assets no GitHub Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas)

O catálogo de CEP, a divisão de e-mail e os demais protótipos ficam como experimentos reproduzíveis. O release continua com cadastro e anexo em assets separados. A geração mensal de estatísticas versiona os Markdown e os JSON do cache da competência.
