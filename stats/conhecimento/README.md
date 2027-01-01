# Estrutura e evolução do CNPJ

Este guia reúne os resultados do projeto CNPJ que ajudam a interpretar os [estudos de compactação](../2026-12/aprendizados.md). Registre aqui os achados que atravessam competências. O [acervo técnico](fontes.md) contém os relatórios completos, o layout da Receita, as séries mensais e os resultados dos experimentos.

## Como comparar os dados

Aceite apenas raízes e ordens compostas inteiramente de dígitos ASCII, antes de converter os campos. Em dezembro de 2026 isso exclui `00.000.000/E08G-12` e deixa **74.791.845 estabelecimentos**. Desconsidere medições antigas que incluíram esse registro. Diferencie a representação literal do CSV, o valor importado no SQLite e o valor publicado no Parquet. Uma conversão numérica pode eliminar zeros à esquerda.

A série cobre 44 competências de maio de 2023 a dezembro de 2026. Em dezembro de 2024 a partição 3 trazia dados de outubro e foi descartada sem substituição. As duas transições adjacentes são parciais. Os resumos usam 41 transições para estabelecimentos e 43 para as demais tabelas. Preserve a marca de cobertura ao reutilizar os [movimentos mensais](fontes/docs/reports/frequencia-2026-12/movimentos.csv).

## Chaves, matrizes e filiais

O [índice validado em dezembro](fontes/lab/cnpj-raizes/README.md) encontrou 71.476.473 raízes com ordem 0001 em todas elas. Só 1.429.573 raízes têm mais de um estabelecimento. As 3.315.372 ordens adicionais permitem representar a chave por presença da raiz e uma lista de exceções. O [índice otimizado](fontes/docs/evolucao-cnpj-binario.md) ocupou 15,31 MB. A ordem 0001 **não determina** o indicador de matriz.

A [auditoria histórica](fontes/docs/adr/0001-chave-de-estabelecimentos.md) usa raiz, ordem e DV. A [validação integral do DV](../2026-12/estabelecimentos/cnpj_dv.md) permite reconstruí-lo nessa competência. Repita a validação a cada publicação antes de omitir a coluna.

**A investigar.** As 71.476.474 linhas de empresas excedem em uma unidade as raízes observadas nos estabelecimentos. Verifique duplicatas e faça anti-joins nos dois sentidos antes de atribuir a diferença a uma empresa sem estabelecimento. Para testar compartilhamento de telefone, domínio, nome fantasia e CNAE, restrinja a análise às raízes com várias ordens. Informe cobertura por raiz e por linha, além das exceções ao valor mais frequente.

## Razão social e MEI

A [série de MEI](fontes/docs/reports/frequencia-2026-12/razao-social-mei.csv) registra 2.565.140 mudanças em que o texto permaneceu idêntico após retirar o sufixo antigo de espaço e 11 dígitos e o novo prefixo da própria raiz em formato `NN.NNN.NNN `. São 45,83% das alterações históricas de razão social. Essa contagem de eventos não mede quantos nomes atuais admitem a transformação.

**Experimento prioritário.** Em [razao_social](../2026-12/empresas/razao_social.md), compare o prefixo literal com a raiz formatada, inclusive zeros e espaço. Guarde uma flag e o restante quando coincidir. Preserve integralmente os demais valores. Meça a coluna regravada com e sem transformação, incluindo a flag, o custo de ler a raiz e a reconstrução exata de todas as linhas. A opção pelo MEI serve para estratificar a análise.

## Endereço e campos opcionais

O [estudo de endereço](fontes/lab/cnpj-raizes/endereco.md) identificou 65.818.556 números compostos apenas de dígitos após importação, incluindo 456.385 zeros. Há 481 variantes classificadas como “sem número” em 7.023.848 linhas. Preserve as grafias e diferencie zero, ausência e texto alfanumérico.

Dos 5.742.664 complementos distintos preenchidos, 4.818.408 aparecem uma vez. Teste tokens recorrentes e sequências numéricas contra o dicionário de textos inteiros. A estimativa de 144,52 MB para tokens vem de uma contagem de bits em formato próprio. Ainda falta medir o Parquet e a latência. Para campos raros, compare o custo conjunto de presença e valores, como no [ensaio de máscaras](fontes/lab/cnpj-raizes/campos.md).

## Estabilidade mensal

Em 2026 a taxa mensal ponderada de alteração do endereço foi 0,249% entre estabelecimentos comparáveis e 0,489% entre os ativos nos dois meses. Em julho, 378.770 das 570.075 alterações incluíram o preenchimento de bairro antes vazio. Quatro transições concentraram 90,74% das mudanças históricas de nome fantasia. Separe preenchimento, remoção e troca ao estimar atualizações incrementais. Uma mudança no cadastro pode refletir uma correção administrativa.

Consulte a [metodologia](fontes/docs/reports/frequencia-2026-12/README.md), os [resumos por campo](fontes/docs/reports/frequencia-2026-12/campos.csv) e a [série por mês](fontes/docs/reports/frequencia-2026-12/mensal.csv). Conte razão social por raiz e contatos por estabelecimento.

## Carga, compactação e consulta

- Preserve o staging e a inserção final ordenada pela chave. No [teste em SSD](fontes/docs/benchmark-estabelecimentos-2025-03.md), a carga direta na ordem dos ZIPs ultrapassou 14 vezes o tempo do staging e foi interrompida.
- O [benchmark Parquet](fontes/docs/benchmark-parquet-2026-12.md) separa leitura de chaves, projeção de dez colunas e carga de uma partição. Compare o mesmo esquema, escritor, ordenação e grupos de linhas. Verifique valores e tipos além da contagem.
- O [registro de 160 bits](fontes/docs/espaco-cnpjs-2026-12.md) cobre apenas uma projeção. Compare bits por linha incluindo índices, catálogos e exceções. Para busca pontual, meça também a montagem do índice, o P95 e a recuperação do texto completo.
- Para séries históricas, diferencie eventos de alterações. O [estudo dos quatro históricos](fontes/docs/reports/armazenamento-historicos.md) grava dois eventos por alteração. Os ganhos de compactação física do SQLite são específicos daquele armazenamento.
- Para autocomplete, os [experimentos de distribuição](fontes/lab/autocomplete-r2/README.md) priorizam custo mensal zero, uma requisição por CNPJ com cache frio, cliente de até 10 KB, armazenamento de até 10 GB e compatibilidade até aproximadamente 2032. No R2, mantenha cada GET Range abaixo de 10 KB, manifesto embutido de até 2 KB e apenas a base corrente. No cenário de 24 pacotes, mire 200 MB por arquivo. Recalcule projeções com a série filtrada antes de decidir sobre publicação.
