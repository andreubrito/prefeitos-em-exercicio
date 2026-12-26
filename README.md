# Prefeitos em exercício no Brasil

Quem está no cargo de prefeito, hoje, em cada um dos 5.569 municípios brasileiros que elegem prefeito, com partido, fonte, endereço e data. Atualizada sempre que algo muda, com uma edição por mês para citar. Só dados públicos.

O Tribunal Superior Eleitoral publica quem foi eleito. Os cadastros públicos que trazem o nome do prefeito demoram a registrar renúncias, mortes, cassações e novas eleições, ou não dizem a data da informação. Em 172 cidades, o prefeito já não é quem venceu em outubro de 2024.

**Retrato de 26/12/2026, posterior à edição 2026-12-r3:** 5.514 cidades confirmadas (99,0%) e 55 a confirmar.

Página com busca por cidade: https://andreubrito.github.io/prefeitos-em-exercicio

## Baixar

| Formato | Arquivo | Tamanho |
|---|---|---|
| CSV | [prefeitos.csv](dados/atual/prefeitos.csv) | 2,4 MB |
| Excel | [prefeitos.xlsx](dados/atual/prefeitos.xlsx) | 988 KB |
| Parquet | [prefeitos.parquet](dados/atual/prefeitos.parquet) | 410 KB |

Recortes prontos, com os mesmos dados:

| O que traz | Arquivo |
|---|---|
| As 172 cidades em que não governa quem venceu em outubro de 2024: quem saiu, quem entrou, desde quando e com que prova | [trocas.csv](dados/atual/trocas.csv) |
| Quem saiu dessas cidades, quando, por quê e onde está escrito | [saidas.csv](dados/atual/saidas.csv) |
| Prefeitos por estado e partido, com quantos têm prova atual da sigla | [partidos.csv](dados/atual/partidos.csv) |
| Um arquivo JSON por estado, para sites e aplicativos | [`uf/SP.json`](dados/atual/uf/SP.json), `uf/BA.json` e assim por diante |

O endereço de todos eles não muda e traz sempre o retrato mais novo. As edições de cada mês, que não mudam depois de publicadas, ficam em [`dados/edicoes`](dados/edicoes): use uma delas para citar ou repetir uma conta. O que mudou desde a última edição está em [`mudancas.csv`](dados/atual/mudancas.csv).

**R**

```r
library(readr)
prefeitos <- read_csv(
  "https://andreubrito.github.io/prefeitos-em-exercicio/dados/atual/prefeitos.csv",
  col_types = cols(ibge = "c", sq_candidato = "c", desde = "c", partido_data = "c")
)
```

**Python**

```python
import pandas as pd
prefeitos = pd.read_csv(
    "https://andreubrito.github.io/prefeitos-em-exercicio/dados/atual/prefeitos.csv",
    dtype={"ibge": str, "sq_candidato": str},
)
```

O CSV usa vírgula, UTF-8 e datas no formato AAAA-MM-DD. O código do IBGE e o número da candidatura devem ser lidos como texto. Exemplos completos, com as contas mais comuns, estão em [`exemplos`](exemplos).

## Juntar com os arquivos do TSE

`sq_candidato` é o número da última candidatura de quem está no cargo. Ele só é único dentro do arquivo de um ano: junte sempre por `candidatura_ano` e `sq_candidato`, que correspondem a `ANO_ELEICAO` e `SQ_CANDIDATO` nos arquivos de [candidatos, bens e votos do TSE](https://dadosabertos.tse.jus.br/). Eleição suplementar feita depois de 2024 está no arquivo de 2024.

## Fotos

A pasta [`fotos`](fotos) tem 5.514 fotos de quem está no cargo, em `fotos/<código do IBGE>.jpg`, com 161 x 225 pontos. São as do registro da última candidatura, publicadas pelo TSE. [`fotos/origem.csv`](fotos/origem.csv) diz de que candidatura veio cada uma. Cidade sem prefeito confirmado não tem foto.

## Por que o prefeito eleito saiu

Nas 172 cidades em que não governa quem venceu em outubro de 2024. Cada cidade conta uma vez:

| Motivo | Cidades |
|---|---|
| Renúncia para concorrer em 2026 | 66 |
| Cassação pela Justiça Eleitoral | 30 |
| Candidatura barrada pela Justiça Eleitoral | 22 |
| Morte | 20 |
| Cassação pela Câmara Municipal | 11 |
| Afastamento pela Justiça | 9 |
| Licença | 5 |
| Renúncia por outro motivo | 5 |
| Perda do mandato por condenação na Justiça | 2 |
| Motivo não encontrado | 2 |

A renúncia para concorrer vem do registro de candidaturas do TSE, que não traz o dia: `saiu_ate` dá o limite. Os outros motivos foram lidos em notícia ou ato, com o endereço. Afastamento já desfeito não entra. Está tudo em [`saidas.csv`](dados/atual/saidas.csv), com estas colunas:

| Coluna | O que traz |
|---|---|
| `ibge` | Código do município no IBGE, com sete dígitos. Leia como texto. |
| `municipio` | Nome do município, segundo o IBGE. |
| `uf` | Sigla do estado. |
| `saiu` | Quem deixou o cargo. A primeira linha de cada cidade é a de quem venceu em outubro de 2024. Se quem entrou no lugar também saiu, há outra linha. |
| `partido` | Partido na eleição em que a pessoa venceu, segundo o TSE. |
| `motivo` | Por que saiu: renúncia para concorrer em 2026, renúncia por outro motivo, morte, cassação pela Justiça Eleitoral, candidatura barrada pela Justiça Eleitoral, cassação pela Câmara Municipal, perda do mandato por condenação na Justiça, afastamento pela Justiça, licença ou motivo não encontrado. |
| `pode_voltar` | "sim" para licença e afastamento pela Justiça, que podem acabar. |
| `saiu_em` | Dia (AAAA-MM-DD) ou mês (AAAA-MM) da saída, segundo a fonte. |
| `saiu_ate` | Último dia possível da saída, quando não há data publicada: o prazo da renúncia de quem concorreu em 2026 (04/04/2026) ou a posse de quem assumiu, se veio antes. |
| `tomou_posse` | "não" para quem venceu e não chegou a assumir. |
| `detalhe` | O que mais a fonte diz, como a causa da cassação ou o prazo do afastamento. |
| `fonte` | Quem publicou. |
| `endereco` | Endereço da matéria, do ato ou dos dados abertos do TSE. |
| `fonte_data` | Data da publicação. Vazia quando a prova é o registro de candidatura no TSE. |

## Antes de usar

1. **"A confirmar" não traz nome.** Não complete a linha com o eleito: é justamente a cidade em que há dúvida.
2. **O partido é menos certo que o nome.** O TSE só divulga a relação de filiados em período eleitoral, e a base usa a cópia mais nova de acesso livre, sempre com a data. Troca feita depois dela só aparece por notícia ou por outro registro. A coluna `partido_prova` diz de onde vem cada sigla:

   | Prova | Cidades |
   |---|---|
   | notícia ou ato de filiação | 336 |
   | registro do TSE: lista de filiados, posto de direção no partido, contribuição de filiado ou candidatura em 2026 | 5.116 |
   | só a eleição, e pode ter mudado | 45 |
   | sem sigla | 17 |

   Em 5.468 cidades a prova é posterior à eleição de 2024. Em 157 a sigla pode ser outra: duas fontes discordam, ou a imprensa contou uma mudança em grupo no estado sem dizer os nomes. A coluna `partido_duvida` diz qual é o caso.

3. **É o retrato de um dia.** Afastamento e cassação se revertem com frequência, e uma troca das últimas semanas pode não aparecer.

## Quanto dá para confiar

Cada nome tem um grau de prova.

| Grau | Prova | Cidades | Igual a quem assinou no diário oficial |
|---|---|---|---|
| A | Ato assinado no diário oficial, ou notícia ou ato lido, com data | 1.252 | é a própria prova |
| B | Dois cadastros públicos ou mais com o mesmo nome | 1.699 | 443 de 444 |
| C | Um cadastro público só | 2.563 | 674 de 677 |

A última coluna refaz a conta sem os diários, só com os cadastros, e compara o nome com o de quem assinou ato oficial.

Todo mês, 40 cidades sorteadas são conferidas às cegas, em fonte de fora dos últimos 60 dias. Na última amostra, 13 de 13 nomes achados estavam certos, e 12 de 12 siglas de partido; nas outras cidades não havia fonte recente.

O método inteiro, com as regras de cada caso, está em [`METODO.md`](METODO.md).

## Colunas

| Coluna | O que traz |
|---|---|
| `ibge` | Código do município no IBGE, com sete dígitos. Leia como texto. |
| `municipio` | Nome do município, segundo o IBGE. |
| `uf` | Sigla do estado. |
| `populacao` | População estimada pelo IBGE. |
| `prefeito` | Nome completo de quem está no cargo. Vazio quando a situação é "a confirmar". |
| `nome_de_urna` | Nome usado na urna, quando a pessoa concorreu em 2024. |
| `situacao` | Como chegou ao cargo: eleito em 2024, eleito em eleição suplementar, vice que assumiu, vice em exercício, interino, assumiu o cargo ou a confirmar. |
| `desde` | Data (AAAA-MM-DD) ou mês (AAAA-MM) da posse, quando a fonte informa. Vazio para quem está no cargo desde 01/01/2025 e quando nenhuma fonte diz. |
| `grau_de_prova` | A: ato assinado no diário oficial, ou notícia ou ato lido, com data. B: dois cadastros públicos ou mais com o mesmo nome. C: um cadastro só. Vazio: a confirmar. |
| `conferido_em` | Data da prova mais nova. |
| `fontes` | O que confirma o nome, com a data de cada fonte, separados por " | ". |
| `enderecos` | Endereço de cada fonte, na mesma ordem. |
| `motivo_da_duvida` | Por que o nome está a confirmar. |
| `partido` | Sigla mais recente encontrada para quem está no cargo. Leia sempre com a coluna partido_prova. |
| `partido_prova` | De onde vem a sigla. "notícia ou ato": filiação publicada, com endereço. "registro do TSE": lista de filiados, posto de direção no partido, contribuição como filiado ou candidatura em 2026; partido_fonte diz qual. "eleição": sigla em que concorreu, que pode ter mudado. |
| `partido_fonte` | Quem informou a sigla. |
| `partido_data` | Data da prova da sigla: publicação da notícia, data da lista de filiados, posse no posto, última contribuição ou eleição. |
| `partido_endereco` | Endereço da notícia ou do ato de filiação. |
| `partido_duvida` | Aviso de que a sigla pode ser outra: duas fontes discordam, ou a imprensa contou uma mudança em grupo no estado sem dizer os nomes. Traz a fonte e a data. Vazia nos demais casos. |
| `eleito` | Quem venceu a última eleição para prefeito, segundo o TSE. |
| `partido_do_eleito` | Partido do eleito na data da eleição. |
| `eleito_em` | Data da eleição. |
| `vice_da_chapa` | Vice eleito na mesma chapa. |
| `partido_do_vice` | Partido do vice na data da eleição. |
| `sq_candidato` | Número (SQ_CANDIDATO) da última candidatura de quem está no cargo, no registro do TSE, a qualquer cargo e com qualquer resultado. Leia como texto. Vazio quando a pessoa nunca concorreu ou o nome está a confirmar. |
| `candidatura_ano` | Ano do arquivo de candidatos do TSE em que o número está. O número só é único junto com o ano. Eleição suplementar feita depois de 2024 fica no arquivo de 2024. |
| `candidatura_cargo` | Cargo que a pessoa disputou nessa candidatura. |
| `candidatura_data` | Data dessa eleição. |

A mesma lista está em [`dados/dicionario.csv`](dados/dicionario.csv) e, para programas, em [`datapackage.json`](datapackage.json).

## Apontar um erro

Use o [formulário de correção](https://github.com/andreubrito/prefeitos-em-exercicio/issues/new/choose), com a cidade, o nome certo e uma prova com data: ato oficial, decisão ou notícia. É preciso ter conta no GitHub. Com prova, a correção entra na edição seguinte ou numa revisão numerada. O aviso fica público no GitHub: não escreva telefone, e-mail nem documento de ninguém.

## Citar

> Prefeitos em exercício no Brasil. Retrato de 26/12/2026, posterior à edição 2026-12-r3. André Brito. Disponível em: https://andreubrito.github.io/prefeitos-em-exercicio.

## Licença e fontes

Os dados estão sob a licença [Creative Commons Atribuição 4.0](LICENSE): qualquer uso é permitido, com crédito. As fontes são o Tribunal Superior Eleitoral (eleitos, candidaturas, fotos e registros de partido; a lista de filiados vem da cópia aberta pela [Base dos Dados](https://basedosdados.org/dataset/e68b1cfd-ca29-4bdc-b687-424d9c59760e)), o CadSUAS (Ministério do Desenvolvimento e Assistência Social), o DigiSUS (Ministério da Saúde), os diários oficiais dos municípios, os sites das prefeituras, a lista de notícias do [GDELT](https://www.gdeltproject.org/), o IBGE e, em cada caso lido, a matéria ou o ato indicado na linha.

A base não traz telefone, e-mail, documento, endereço de pessoa nem avaliação política.

## In English

**Mayors in office in Brazil** lists who currently holds the mayor's office in each of the 5.569 Brazilian municipalities that elect one, with party, evidence grade, source, link and date. Brazil's electoral court publishes who was elected, not who is in office today. Rows marked `a confirmar` are unconfirmed and carry no name on purpose. Party affiliation is less certain than the name: check `partido_prova`. Released monthly under CC BY 4.0.
