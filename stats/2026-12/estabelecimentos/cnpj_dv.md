# estabelecimentos.cnpj_dv

## Tipo e evidências

Dígito verificador derivado da raiz e da ordem por módulo 11. [Manual da Receita Federal](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj/manual-dv-cnpj.pdf)

- Parquet BYTE_ARRAY com tipo lógico UTF-8.
- Contagem integral: 74,791,845 registros, 74,791,845 preenchidos, 0 vazios ou nulos, 100 distintos preenchidos.
- Comprimento em caracteres, mínimo / média / máximo: 2 / 2.00 / 2.
- Custo comprimido de referência: **18,899 MB** nos chunks Parquet.

## Exceções e normalização

Perfil baseado em 66,244 linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.

- Vazios literais: 0; nulos: 0; somente espaços: 0; espaços nas bordas: 0; não ASCII: 0.
- Apenas dígitos ASCII: 66244; alfanuméricos ASCII maiúsculos: 66244; zero inicial em texto com mais de um caractere: 12195.
- Comprimentos mais frequentes, em caracteres e ocorrências: 2 → 66244.
- Distintos amostrais após normalização diagnóstica: 100 originais, 100 após trim, 100 após trim e maiúsculas.
- Marcadores candidatos após trim e maiúsculas: nenhum observado. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.

## Alternativas de armazenamento

- Dicionário global: **7 bits** por preenchido. Com ausência no mesmo alfabeto, **7 bits** por posição e **65,443 MB** no fluxo bruto de IDs, antes de dicionário e metadados.
- Presença separada: bitmap bruto de 9,349 MB e fluxo de IDs preenchidos de 65,443 MB. Compare com posições esparsas, bitmap comprimido e RLE.
- Na amostra, o valor preenchido mais frequente apareceu 2203 vezes, e houve 65950 sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.
- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = 69296 bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = 65208 bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.
- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.
- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.

### Eliminação do DV

Validação integral: **74,791,845 linhas**, **0** bases fora do formato e **0** DVs divergentes nas bases calculáveis.
Remover o fluxo atual de DV elimina **18,899 MB** dos chunks comprimidos. O ganho líquido no binário próprio depende do custo de posições e valores excepcionais.
Use 0 bits por linha em que o DV possa ser reconstruído. Para divergência ou base inválida, grave posição e DV original. Valide a regra em cada competência.

[Layout da Receita Federal](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
