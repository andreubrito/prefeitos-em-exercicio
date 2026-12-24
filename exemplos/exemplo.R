# Prefeitos em exercício: leitura e três contas comuns
library(readr)
library(dplyr)

endereco <- "https://andreubrito.github.io/prefeitos-em-exercicio/dados/atual/prefeitos.csv"
prefeitos <- read_csv(endereco, col_types = cols(ibge = "c", sq_candidato = "c", desde = "c", partido_data = "c"))

# 1. Quantas cidades estão confirmadas, por grau de prova
prefeitos |> count(situacao == "a confirmar", grau_de_prova)

# 2. Prefeitos por partido, com a prova de cada sigla à vista
prefeitos |>
  filter(situacao != "a confirmar") |>
  count(partido, partido_prova, sort = TRUE)

# 3. Cidades em que o prefeito já não é o eleito em outubro de 2024, por estado
prefeitos |>
  filter(!situacao %in% c("a confirmar", "eleito em 2024")) |>
  count(uf, sort = TRUE)
