# CNPJ em Parquet

O workflow **CNPJ mensal** verifica os [releases](https://github.com/neves/cnpj-parquet/releases) diariamente às 09h17 de Brasília. A partir do dia 15 procura a primeira competência pendente desde dezembro de 2026. Se faltar algum dos 37 ZIPs no [espelho](https://dados-abertos-rf-cnpj.casadosdados.com.br/arquivos/) ou uma etapa falhar, volta a tentar no dia seguinte, inclusive na virada do mês. Após publicar, só a verificação diária permanece ativa até o próximo dia 15.

Em **Actions → CNPJ mensal → Run workflow**, a execução manual segue a mesma regra. O conversor é compilado uma vez. Cada ZIP tem um job próprio, com até dez simultâneos. Os logs separam download, staging, ordenação, escrita, validação e publicação. A publicação confere os 37 nomes e os anexos antes de abrir o release. A contagem de 74.791.845 estabelecimentos é específica de dezembro de 2026.

## Conversão local

Com Rust e unzip instalados, execute em uma pasta que contenha o ZIP da Receita com um único CSV sem cabeçalho.

```sh
cargo run --release --locked -- Estabelecimentos7.zip
```

A saída fica ao lado do ZIP. O conversor interpreta Latin-1 e separador ponto e vírgula. Todas as colunas são texto UTF-8, inclusive datas, códigos com zeros à esquerda e campos vazios. Arquivos com CNPJ exigem oito dígitos na raiz e, para estabelecimentos, quatro na ordem. Cada partição é preparada em memória e gravada em Parquet com Zstd, em ordem de raiz, ordem e DV quando aplicáveis. Empates e tabelas de domínio mantêm a ordem original.

As partições são independentes. Não há deduplicação entre ZIPs, junções, comparação histórica nem dependência de SQLite. O uso de memória cresce com o tamanho descompactado de uma partição.

## Estatísticas dos Parquets

Com o mise instalado, execute em um checkout do projeto, passando o diretório dos Parquets consolidados.

```sh
mise trust
mise run stats 2026-12 final
```

O mise gerencia o Python e o uv, que instala as dependências do arquivo de lock. Os relatórios são gravados em `stats/<release>/`. As contagens exatas e as demais estatísticas calculadas ficam em `stats/<release>/cache/`, em JSON versionado. O script valida o SHA-256 de cada Parquet antes de reaproveitar seus resultados. O workflow mensal gera esses arquivos a partir dos Parquets consolidados e envia um commit com a competência antes de publicar o release.

### Dossiês de codificação

Após gerar os relatórios da competência, rode:

```sh
mise run dossies 2026-12 final
```

Cada tabela ganha uma pasta em `stats/<release>/` com um Markdown por coluna. Os dossiês combinam as contagens integrais do relatório com perfis de formato, exceções e testes de codificação. Para tabelas de até 100 mil linhas, o perfil cobre todo o arquivo. Para tabelas maiores, usa uma amostra determinística de até oito grupos de linhas distribuídos pelo arquivo. A verificação do dígito do CNPJ em estabelecimentos cobre todas as linhas.

O cache dos perfis fica em `stats/<release>/cache/perfis/`. A chave inclui o SHA-256 do Parquet e a versão das consultas. Mudanças apenas no texto dos dossiês reutilizam o perfil. Para analisar uma tabela isolada, use `mise exec -- uv run --locked python -m analises.dossies 2026-12 final --tabela estabelecimentos`.

### Medição de compactação

Os scripts experimentais ficam em `analises/`. O release mantém os Parquets de cadastro e anexo de estabelecimentos como arquivos separados, alinhados por linha.

A decisão sobre separar logradouros, os resultados de busca e as demais medições estão nos [aprendizados de dezembro de 2026](stats/2026-12/aprendizados.md).
Consulte também o [guia de estrutura e evolução do CNPJ](stats/conhecimento/README.md) e o [acervo de experimentos e séries históricas](stats/conhecimento/fontes.md).

Para medir o tamanho materializado dos dicionários candidatos e comparar formas de empacotar as flags de presença de estabelecimentos, use:

```sh
mise exec -- uv run --locked python -m analises.medir_compactacao 2026-12 final
```

A medição usa os Parquets da competência e as estatísticas já geradas. O relatório fica em `stats/<release>/medicao-compactacao.md`, com resultados reutilizáveis em `stats/<release>/cache/compactacao/`.

Para medir dicionários globais e locais com IDs comprimidos em blocos, rode:

```sh
mise exec -- uv run --locked python -m analises.medir_ids_blocos 2026-12 final
```

O resultado fica em `stats/<release>/ids-por-bloco.md`. As consultas podem usar vários GB de espaço temporário. Use `--temporarios` para escolher o disco.

Para prototipar um catálogo de logradouros e medir o impacto na busca e no tamanho:

```sh
mise exec -- uv run --locked python -m analises.prototipo_endereco final /caminho/para/prototipo
```

O protótipo preserva as fontes e grava um Parquet com cadastro e anexo reunidos, um catálogo e as medições em JSON na pasta indicada. A medição do e-mail usa duas versões temporárias com as mesmas opções de escrita.

## Schema

O release publica um Parquet por categoria. Empresas e sócios reúnem as dez partições da origem. Estabelecimentos cabe em dois arquivos gravados na mesma ordem: `estabelecimentos.parquet` traz o cadastro e `estabelecimentos-anexo.parquet` traz o endereço longo, o município e o fax. A linha *i* de um é a linha *i* do outro, e os row groups têm 131.072 linhas. Toda coluna é `string` UTF-8 e obrigatória. O CSV não tem nulo: o campo vazio continua vazio. Data é `AAAAMMDD`. Código numérico conserva os zeros à esquerda.

### empresas.parquet

| Coluna | Conteúdo |
| --- | --- |
| cnpj_basico | Oito dígitos da raiz do CNPJ |
| razao_social | Razão social ou nome empresarial |
| natureza_juridica | Código da natureza jurídica |
| qualificacao_responsavel | Código da qualificação do responsável |
| capital_social | Valor com vírgula decimal |
| porte_empresa | Código do porte |
| ente_federativo_responsavel | Ente federativo responsável, quando houver |

### estabelecimentos.parquet

| Coluna | Conteúdo |
| --- | --- |
| cnpj_basico | Oito dígitos da raiz do CNPJ |
| cnpj_ordem | Quatro dígitos da ordem do estabelecimento |
| cnpj_dv | Dois dígitos verificadores |
| identificador_matriz_filial | `1` matriz, `2` filial |
| nome_fantasia | Nome fantasia |
| situacao_cadastral | Código da situação cadastral |
| data_situacao_cadastral | Data da situação cadastral |
| motivo_situacao_cadastral | Código do motivo da situação cadastral |
| nome_cidade_exterior | Cidade no exterior |
| pais | Código do país |
| data_inicio_atividade | Data de início da atividade |
| cnae_fiscal_principal | CNAE principal, sete dígitos |
| numero | Número |
| complemento | Complemento |
| cep | CEP, oito dígitos |
| uf | Sigla da UF |
| ddd_1 | DDD do telefone principal |
| telefone_1 | Telefone principal |
| ddd_2 | DDD do segundo telefone |
| telefone_2 | Segundo telefone |
| situacao_especial | Situação especial |
| data_situacao_especial | Data da situação especial |

### estabelecimentos-anexo.parquet

Mesma quantidade de linhas e a mesma ordem de `estabelecimentos.parquet`. Os tamanhos medidos estão em [estabelecimentos.md](estabelecimentos.md).

| Coluna | Conteúdo |
| --- | --- |
| cnae_fiscal_secundaria | CNAEs secundários de sete dígitos, separados por vírgula |
| tipo_logradouro | Tipo de logradouro |
| logradouro | Logradouro |
| bairro | Bairro |
| municipio | Código do município |
| ddd_fax | DDD do fax |
| fax | Fax |
| correio_eletronico | Correio eletrônico |

### socios.parquet

| Coluna | Conteúdo |
| --- | --- |
| cnpj_basico | Oito dígitos da raiz do CNPJ |
| identificador_socio | `1` pessoa jurídica, `2` pessoa física, `3` estrangeiro |
| nome_socio | Nome do sócio |
| cnpj_cpf_socio | CNPJ ou CPF do sócio |
| qualificacao_socio | Código da qualificação do sócio |
| data_entrada_sociedade | Data de entrada na sociedade |
| pais | Código do país |
| representante_legal | CPF do representante legal |
| nome_representante | Nome do representante legal |
| qualificacao_representante_legal | Código da qualificação do representante legal |
| faixa_etaria | Código da faixa etária |

### simples.parquet

| Coluna | Conteúdo |
| --- | --- |
| cnpj_basico | Oito dígitos da raiz do CNPJ |
| opcao_simples | Opção pelo Simples |
| data_opcao_simples | Data de opção pelo Simples |
| data_exclusao_simples | Data de exclusão do Simples |
| opcao_mei | Opção pelo MEI |
| data_opcao_mei | Data de opção pelo MEI |
| data_exclusao_mei | Data de exclusão do MEI |

### cnaes.parquet, motivos.parquet, municipios.parquet, naturezas.parquet, paises.parquet e qualificacoes.parquet

| Coluna | Conteúdo |
| --- | --- |
| codigo | Código do domínio |
| descricao | Descrição do código |
