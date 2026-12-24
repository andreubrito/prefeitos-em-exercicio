"""Prefeitos em exercício: leitura e três contas comuns."""
import sys

import pandas as pd

ENDERECO = "https://andreubrito.github.io/prefeitos-em-exercicio/dados/atual/prefeitos.csv"
prefeitos = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else ENDERECO, dtype={"ibge": str, "sq_candidato": str})
certos = prefeitos[prefeitos["situacao"] != "a confirmar"]

# 1. Quantas cidades estão confirmadas, por grau de prova
print(prefeitos["grau_de_prova"].fillna("a confirmar").value_counts(), "\n")

# 2. Prefeitos por partido, com a prova de cada sigla à vista
print(certos.pivot_table(index="partido", columns="partido_prova", values="ibge", aggfunc="count", fill_value=0), "\n")

# 3. Cidades em que o prefeito já não é o eleito em outubro de 2024, por estado
print(certos[certos["situacao"] != "eleito em 2024"].groupby("uf").size().sort_values(ascending=False))
