# {{NOME}}

{{AVISO}}

Quem está no cargo de prefeito, hoje, em cada um dos {{MUNICIPIOS}} municípios brasileiros que elegem prefeito, com partido, fonte, endereço e data. Atualizada sempre que algo muda, com uma edição por mês para citar. Só dados públicos.

O Tribunal Superior Eleitoral publica quem foi eleito. Os cadastros públicos que trazem o nome do prefeito demoram a registrar renúncias, mortes, cassações e novas eleições, ou não dizem a data da informação. Em {{FORA}} cidades, o prefeito já não é quem venceu em outubro de 2024.

**{{ROTULO}}:** {{CONFIRMADOS}} cidades confirmadas ({{PCT_CONFIRMADOS}}) e {{A_CONFIRMAR}} a confirmar.

Página com busca por cidade: {{PAGINA}}

## Baixar

| Formato | Arquivo | Tamanho |
|---|---|---|
| CSV | [prefeitos.csv](dados/atual/prefeitos.csv) | {{TAM_CSV}} |
| Excel | [prefeitos.xlsx](dados/atual/prefeitos.xlsx) | {{TAM_XLSX}} |
| Parquet | [prefeitos.parquet](dados/atual/prefeitos.parquet) | {{TAM_PARQUET}} |

Recortes prontos, com os mesmos dados:

| O que traz | Arquivo |
|---|---|
| As {{FORA}} cidades em que não governa quem venceu em outubro de 2024: quem saiu, quem entrou, desde quando e com que prova | [trocas.csv](dados/atual/trocas.csv) |
| Quem saiu dessas cidades, quando, por quê e onde está escrito | [saidas.csv](dados/atual/saidas.csv) |
| Prefeitos por estado e partido, com quantos têm prova atual da sigla | [partidos.csv](dados/atual/partidos.csv) |
| Um arquivo JSON por estado, para sites e aplicativos | [`uf/SP.json`](dados/atual/uf/SP.json), `uf/BA.json` e assim por diante |

O endereço de todos eles não muda e traz sempre o retrato mais novo. As edições de cada mês, que não mudam depois de publicadas, ficam em [`dados/edicoes`](dados/edicoes): use uma delas para citar ou repetir uma conta. O que mudou desde a última edição está em [`mudancas.csv`](dados/atual/mudancas.csv).

**R**

```r
library(readr)
prefeitos <- read_csv(
  "{{PAGINA}}/dados/atual/prefeitos.csv",
  col_types = cols(ibge = "c", sq_candidato = "c", desde = "c", partido_data = "c")
)
```

**Python**

```python
import pandas as pd
prefeitos = pd.read_csv(
    "{{PAGINA}}/dados/atual/prefeitos.csv",
    dtype={"ibge": str, "sq_candidato": str},
)
```

O CSV usa vírgula, UTF-8 e datas no formato AAAA-MM-DD. O código do IBGE e o número da candidatura devem ser lidos como texto. Exemplos completos, com as contas mais comuns, estão em [`exemplos`](exemplos).

## Juntar com os arquivos do TSE

`sq_candidato` é o número da última candidatura de quem está no cargo. Ele só é único dentro do arquivo de um ano: junte sempre por `candidatura_ano` e `sq_candidato`, que correspondem a `ANO_ELEICAO` e `SQ_CANDIDATO` nos arquivos de [candidatos, bens e votos do TSE](https://dadosabertos.tse.jus.br/). Eleição suplementar feita depois de 2024 está no arquivo de 2024.

## Fotos

A pasta [`fotos`](fotos) tem {{FOTOS}} fotos de quem está no cargo, em `fotos/<código do IBGE>.jpg`, com 161 x 225 pontos. São as do registro da última candidatura, publicadas pelo TSE. [`fotos/origem.csv`](fotos/origem.csv) diz de que candidatura veio cada uma. Cidade sem prefeito confirmado não tem foto.

## Por que o prefeito eleito saiu

Nas {{FORA}} cidades em que não governa quem venceu em outubro de 2024. Cada cidade conta uma vez:

| Motivo | Cidades |
|---|---|
{{MOTIVOS}}

A renúncia para concorrer vem do registro de candidaturas do TSE, que não traz o dia: `saiu_ate` dá o limite. Os outros motivos foram lidos em notícia ou ato, com o endereço. Afastamento já desfeito não entra. Está tudo em [`saidas.csv`](dados/atual/saidas.csv), com estas colunas:

| Coluna | O que traz |
|---|---|
{{COLUNAS_SAIDAS}}

## Antes de usar

1. **"A confirmar" não traz nome.** Não complete a linha com o eleito: é justamente a cidade em que há dúvida.
2. **O partido é menos certo que o nome.** O TSE só divulga a relação de filiados em período eleitoral, e a base usa a cópia mais nova de acesso livre, sempre com a data. Troca feita depois dela só aparece por notícia ou por outro registro. A coluna `partido_prova` diz de onde vem cada sigla:

   | Prova | Cidades |
   |---|---|
   | notícia ou ato de filiação | {{P_LIDO}} |
   | registro do TSE: lista de filiados, posto de direção no partido, contribuição de filiado ou candidatura em 2026 | {{P_TSE}} |
   | só a eleição, e pode ter mudado | {{P_ELEICAO}} |
   | sem sigla | {{P_NENHUM}} |

   Em {{DEPOIS}} cidades a prova é posterior à eleição de 2024. Em {{DUVIDAS}} a sigla pode ser outra: duas fontes discordam, ou a imprensa contou uma mudança em grupo no estado sem dizer os nomes. A coluna `partido_duvida` diz qual é o caso.

3. **É o retrato de um dia.** Afastamento e cassação se revertem com frequência, e uma troca das últimas semanas pode não aparecer.

## Quanto dá para confiar

Cada nome tem um grau de prova.

| Grau | Prova | Cidades | Igual a quem assinou no diário oficial |
|---|---|---|---|
| A | Ato assinado no diário oficial, ou notícia ou ato lido, com data | {{GRAU_A}} | é a própria prova |
| B | Dois cadastros públicos ou mais com o mesmo nome | {{GRAU_B}} | {{DIARIO_B}} |
| C | Um cadastro público só | {{GRAU_C}} | {{DIARIO_C}} |

A última coluna refaz a conta sem os diários, só com os cadastros, e compara o nome com o de quem assinou ato oficial.

{{AMOSTRA}}

O método inteiro, com as regras de cada caso, está em [`METODO.md`](METODO.md).

## Colunas

| Coluna | O que traz |
|---|---|
{{COLUNAS}}

A mesma lista está em [`dados/dicionario.csv`](dados/dicionario.csv) e, para programas, em [`datapackage.json`](datapackage.json).

## Apontar um erro

{{CORRECAO}} Com prova, a correção entra na edição seguinte ou numa revisão numerada. O aviso fica público no GitHub: não escreva telefone, e-mail nem documento de ninguém.

## Citar

> {{CITACAO}}

## Licença e fontes

Os dados estão sob a licença [Creative Commons Atribuição 4.0](LICENSE): qualquer uso é permitido, com crédito. As fontes são o Tribunal Superior Eleitoral (eleitos, candidaturas, fotos e registros de partido; a lista de filiados vem da cópia aberta pela [Base dos Dados](https://basedosdados.org/dataset/e68b1cfd-ca29-4bdc-b687-424d9c59760e)), o CadSUAS (Ministério do Desenvolvimento e Assistência Social), o DigiSUS (Ministério da Saúde), os diários oficiais dos municípios, os sites das prefeituras, a lista de notícias do [GDELT](https://www.gdeltproject.org/), o IBGE e, em cada caso lido, a matéria ou o ato indicado na linha.

A base não traz telefone, e-mail, documento, endereço de pessoa nem avaliação política.

## In English

**{{NOME_EN}}** lists who currently holds the mayor's office in each of the {{MUNICIPIOS}} Brazilian municipalities that elect one, with party, evidence grade, source, link and date. Brazil's electoral court publishes who was elected, not who is in office today. Rows marked `a confirmar` are unconfirmed and carry no name on purpose. Party affiliation is less certain than the name: check `partido_prova`. Released monthly under CC BY 4.0.
