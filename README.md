# Prefeitos em exercício no Brasil

Versão de teste, ainda não aberta ao público.

Quem está no cargo de prefeito, hoje, em cada um dos 5.569 municípios brasileiros que elegem prefeito, com partido, fonte, endereço e data. A edição sai uma vez por mês e usa só dados públicos.

O Tribunal Superior Eleitoral publica quem foi eleito. Não há cadastro público e permanente que diga quem governa agora, depois de renúncias, mortes, cassações e novas eleições. Em 171 cidades, o prefeito já não é quem venceu em outubro de 2024.

**Edição 2026-12-r1, retrato de 24/12/2026:** 5.512 cidades confirmadas (99,0%) e 57 a confirmar.

Página com busca por cidade: https://andreubrito.github.io/prefeitos-em-exercicio

## Baixar

| Formato | Arquivo | Tamanho |
|---|---|---|
| CSV | [prefeitos.csv](dados/atual/prefeitos.csv) | 2,2 MB |
| Excel | [prefeitos.xlsx](dados/atual/prefeitos.xlsx) | 891 KB |
| Parquet | [prefeitos.parquet](dados/atual/prefeitos.parquet) | 390 KB |

O endereço dos três não muda e traz sempre a última edição. As anteriores ficam em [`dados/edicoes`](dados/edicoes), e a lista do que mudou de um mês para o outro, em [`mudancas.csv`](dados/atual/mudancas.csv).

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

A pasta [`fotos`](fotos) tem 5.512 fotos de quem está no cargo, em `fotos/<código do IBGE>.jpg`, com 161 x 225 pontos. São as do registro da última candidatura, publicadas pelo TSE. [`fotos/origem.csv`](fotos/origem.csv) diz de que candidatura veio cada uma. Cidade sem prefeito confirmado não tem foto.

## Antes de usar

1. **"A confirmar" não traz nome.** Não complete a linha com o eleito: é justamente a cidade em que há dúvida.
2. **O partido é menos certo que o nome.** Nenhum órgão publica a filiação atual dos prefeitos. A coluna `partido_prova` diz de onde vem cada sigla:

   | Prova | Cidades |
   |---|---|
   | notícia ou ato de filiação | 143 |
   | registro do TSE, para quem dirige o partido | 2.278 |
   | só a eleição, e pode ter mudado | 3.084 |
   | sem sigla | 7 |

3. **É o retrato de um dia.** Afastamento e cassação se revertem com frequência, e uma troca das últimas semanas pode não aparecer.

## Quanto dá para confiar

Cada nome tem um grau de prova.

| Grau | Prova | Cidades | Igual a quem assinou no diário oficial |
|---|---|---|---|
| A | Ato assinado no diário oficial, ou notícia ou ato lido, com data | 1.246 | é a própria prova |
| B | Dois cadastros públicos ou mais com o mesmo nome | 1.695 | 441 de 442 |
| C | Um cadastro público só | 2.571 | 674 de 677 |

A última coluna refaz a conta sem os diários, só com os cadastros, e compara o nome com o de quem assinou ato oficial. O método inteiro, com as regras de cada caso, está em [`METODO.md`](METODO.md).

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
| `partido_prova` | De onde vem a sigla. "notícia ou ato": filiação publicada, com endereço. "registro do TSE": a pessoa dirige o partido na cidade, no estado ou no país. "eleição": sigla em que concorreu, que pode ter mudado. |
| `partido_fonte` | Quem informou a sigla. |
| `partido_data` | Data da fonte da sigla. |
| `partido_endereco` | Endereço da notícia ou do ato de filiação. |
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

O endereço para correções será definido antes da abertura. Com prova, a correção entra na edição seguinte ou numa revisão numerada. Os dados de quem avisa não são publicados.

## Citar

> Prefeitos em exercício no Brasil. Edição 2026-12-r1, retrato de 24/12/2026. Disponível em: https://andreubrito.github.io/prefeitos-em-exercicio.

## Licença e fontes

Os dados estão sob a licença [Creative Commons Atribuição 4.0](LICENSE): qualquer uso é permitido, com crédito. As fontes são o Tribunal Superior Eleitoral (eleitos, candidaturas e fotos), o CadSUAS (Ministério do Desenvolvimento e Assistência Social), o DigiSUS (Ministério da Saúde), os diários oficiais dos municípios, os sites das prefeituras, a lista de notícias do [GDELT](https://www.gdeltproject.org/), o IBGE e, em cada caso lido, a matéria ou o ato indicado na linha.

A base não traz telefone, e-mail, documento, endereço de pessoa nem avaliação política.

## In English

**Mayors in office in Brazil** lists who currently holds the mayor's office in each of the 5.569 Brazilian municipalities that elect one, with party, evidence grade, source, link and date. Brazil's electoral court publishes who was elected, not who is in office today. Rows marked `a confirmar` are unconfirmed and carry no name on purpose. Party affiliation is less certain than the name: check `partido_prova`. Released monthly under CC BY 4.0.
