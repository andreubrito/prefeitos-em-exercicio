"""Confere os arquivos publicados: os três formatos trazem a mesma coisa, toda linha tem prova e nada pessoal escapou.

Uso: python3 testes/conferir.py
"""
import csv
import hashlib
import json
import os
import re
import sys

import duckdb
from openpyxl import load_workbook

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cam = lambda *p: os.path.join(RAIZ, *p)
PESSOAL = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}|[\w.+-]+@[\w-]+\.[\w.]+|\(\d{2}\)\s?9?\d{4}-?\d{4}")
falhas = 0


def confere(ok, texto):
    global falhas
    falhas += not ok
    print("ok   " if ok else "FALHA", texto)


def ler(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


atual = ler(cam("dados", "atual", "prefeitos.csv"))
with open(cam("dados", "atual", "edicao.json"), encoding="utf-8") as f:
    ed = json.load(f)
with open(cam("projeto.json"), encoding="utf-8") as f:
    pj = json.load(f)
cols = list(atual[0])
confere(len(atual) == 5569 == len({x["ibge"] for x in atual}), f"{len(atual)} municípios, sem repetição")
confere(all(re.fullmatch(r"\d{7}", x["ibge"]) for x in atual), "código do IBGE com sete dígitos")
certos = [x for x in atual if x["situacao"] != "a confirmar"]
confere(len(certos) == ed["confirmados"] and len(atual) - len(certos) == ed["a_confirmar"], f"{len(certos)} confirmados e {len(atual) - len(certos)} a confirmar, como em edicao.json")
confere(all(x["prefeito"] and x["grau_de_prova"] in "ABC" and x["conferido_em"] and x["enderecos"].startswith("http") for x in certos), "todo nome tem grau de prova, data e endereço")
confere(all(not x["prefeito"] and not x["partido"] and x["motivo_da_duvida"] for x in atual if x["situacao"] == "a confirmar"), "linha a confirmar sai sem nome, sem partido e com motivo")
confere(all(x["partido_prova"] for x in atual if x["partido"]), "toda sigla diz de onde veio")
com = [x for x in atual if x["sq_candidato"]]
confere(all(x["prefeito"] and x["candidatura_ano"] in ("2020", "2022", "2024", "2026") and x["candidatura_cargo"] and x["candidatura_data"] and x["sq_candidato"].isdigit() for x in com) and len({(x["candidatura_ano"], x["sq_candidato"]) for x in com}) == len(com) >= 0.99 * len(certos),
        f"{len(com)} de {len(certos)} nomes com o número da última candidatura, com ano, cargo e data, sem repetir")
origem = {x["ibge"]: (x["candidatura_ano"], x["sq_candidato"]) for x in ler(cam("fotos", "origem.csv"))}
arquivos = {f[:-4] for f in os.listdir(cam("fotos")) if f.endswith(".jpg")}
confere(arquivos == set(origem) and all(origem[x["ibge"]] == (x["candidatura_ano"], x["sq_candidato"]) for x in atual if x["ibge"] in origem), f"{len(arquivos)} fotos, todas da candidatura de quem está no cargo")
confere(not any(PESSOAL.search(v) for x in atual for v in x.values()), "sem CPF, telefone ou e-mail")

parq = duckdb.execute("SELECT * FROM read_parquet(?)", [cam("dados", "atual", "prefeitos.parquet")])
nomes = [d[0] for d in parq.description]
txt = lambda v: "" if v is None else str(v)
confere(nomes == cols and [[txt(v) for v in r] for r in parq.fetchall()] == [[x[c] for c in cols] for x in atual], "Parquet igual ao CSV, célula por célula")
folha = load_workbook(cam("dados", "atual", "prefeitos.xlsx"), read_only=True)["Prefeitos"].iter_rows(values_only=True)
confere(list(next(folha)) == cols and [[txt(v) for v in r] for r in folha] == [[x[c] for c in cols] for x in atual], "Excel igual ao CSV, célula por célula")

sai = ler(cam("dados", "atual", "saidas.csv"))
tro, par = ler(cam("dados", "atual", "trocas.csv")), ler(cam("dados", "atual", "partidos.csv"))
fora = {x["ibge"]: x for x in certos if x["situacao"] != "eleito em 2024"}
confere(len(tro) == len(fora) and all(all(fora[x["ibge"]][c] == v for c, v in x.items() if c in cols) for x in tro), f"{len(tro)} trocas, iguais às da planilha inteira")
primeira = {}
for x in sai:
    primeira.setdefault(x["ibge"], x)
data = re.compile(r"\d{4}-\d\d(-\d\d)?")
confere(set(primeira) <= set(fora) and len(primeira) >= 0.9 * len(fora) and all(x["saiu"] and x["partido"] and x["motivo"] and x["fonte"] and x["endereco"].startswith("https://") and not (x["saiu_em"] and x["saiu_ate"])
        and all(data.fullmatch(x[c]) for c in ("saiu_em", "saiu_ate", "fonte_data") if x[c]) and not any(PESSOAL.search(v) for v in x.values()) for x in sai), f"{len(sai)} saídas em {len(primeira)} das {len(fora)} cidades com troca, todas com motivo, fonte e endereço")
confere(all([x["saiu"], x["motivo_da_saida"], x["saiu_em"], x["saiu_ate"]] == ([primeira[x["ibge"]][c] for c in ("saiu", "motivo", "saiu_em", "saiu_ate")] if x["ibge"] in primeira else [""] * 4) for x in tro), "trocas com o mesmo motivo e a mesma data das saídas")
confere(sum(ed["saidas_por_motivo"].values()) == len(primeira) and all(sum(x["motivo"] == m for x in primeira.values()) == n for m, n in ed["saidas_por_motivo"].items()), "soma por motivo igual às cidades com saída")
confere(sum(int(x["prefeitos"]) for x in par) == len(certos) and all(int(x["prefeitos"]) >= int(x["com_prova_atual"]) for x in par) and len({(x["uf"], x["partido"]) for x in par}) == len(par), "soma dos prefeitos por partido igual aos confirmados")
ufs = {}
for f in sorted(os.listdir(cam("dados", "atual", "uf"))):
    with open(cam("dados", "atual", "uf", f), encoding="utf-8") as a:
        d = json.load(a)
    confere(d["edicao"] == ed["edicao"] and f == d["uf"] + ".json", f"{f} é da edição atual") if d["edicao"] != ed["edicao"] or f != d["uf"] + ".json" else None
    ufs |= {y["ibge"]: (y, " | ".join(z["endereco"] for z in y["fontes"])) for y in d["cidades"]}
confere(len(ufs) == len(atual) and all(ufs[x["ibge"]][1] == x["enderecos"] and all(txt(ufs[x["ibge"]][0][c]) == x[c] for c in cols if c not in ("fontes", "enderecos")) for x in atual), "arquivos por estado iguais ao CSV, cidade por cidade")

with open(cam("pagina", "dados.json"), encoding="utf-8") as f:
    pag = json.load(f)
i = {c: n for n, c in enumerate(pag["campos"])}
confere({l[i["ibge"]] for l in pag["linhas"] if l[i["foto"]]} == arquivos, "página mostra foto só onde há arquivo")
confere([[l[i["ibge"]], l[i["prefeito"]], l[i["partido"]], pag["textos"][l[i["situacao"]]], pag["textos"][l[i["prova"]]], l[i["sq"]]] for l in pag["linhas"]] == [[x["ibge"], x["prefeito"], x["partido"], x["situacao"], x["partido_prova"], x["sq_candidato"]] for x in atual], "página com os mesmos nomes, partidos, situações, provas e candidaturas do CSV")
s = {c: n for n, c in enumerate(pag["campos_saida"])}
confere(sorted([i_, l[s["nome"]], pag["textos"][l[s["motivo"]]], l[s["em"]], l[s["ate"]], pag["textos"][l[s["url"]]]] for i_, ls in pag["saidas"].items() for l in ls) == sorted([x["ibge"], x["saiu"], x["motivo"], x["saiu_em"], x["saiu_ate"], x["endereco"]] for x in sai) and dict(pag["motivos"]) == ed["saidas_por_motivo"], "página com as mesmas saídas do CSV")
for nome in sorted(os.listdir(cam("dados", "edicoes"))) + [None]:
    pasta = cam("dados", "edicoes", nome) if nome else cam("dados", "atual")
    with open(os.path.join(pasta, "edicao.json"), encoding="utf-8") as f:
        soma = json.load(f)["sha256"]
    confere(all(hashlib.sha256(open(os.path.join(pasta, a), "rb").read()).hexdigest() == h for a, h in soma.items()), f"arquivos de {nome or 'atual'} sem alteração desde a geração")
edicoes = {}
for nome in os.listdir(cam("dados", "edicoes")):
    with open(cam("dados", "edicoes", nome, "edicao.json"), encoding="utf-8") as f:
        edicoes[nome] = json.load(f)["retrato_de"]
ultima = max(edicoes, key=lambda n: (edicoes[n], n))
if ed["edicao"] in edicoes:
    with open(cam("dados", "edicoes", ultima, f"prefeitos-{ultima}.csv"), "rb") as a, open(cam("dados", "atual", "prefeitos.csv"), "rb") as b:
        confere(ed["edicao"] == ultima and a.read() == b.read(), "a edição mais nova é a que está no endereço fixo")
else:
    confere(ed["edicao"] == ed["retrato_de"] >= edicoes[ultima] and ed["anterior"] == ultima, f"retrato de {ed['retrato_de']}, posterior à edição {ultima}")
soltos = [f for f in ("README.md", "index.html", "CITATION.cff") if "{{" in open(cam(f), encoding="utf-8").read()]
confere(not soltos, "nenhum campo do modelo ficou sem preencher")
confere(not pj["aberto"] or bool(pj["responsavel"] and pj["contato"]), "base aberta só com responsável e contato definidos" if pj["aberto"] else "versão de teste, com o aviso à vista")
confere(pj["aberto"] or all("Versão de teste" in open(cam(f), encoding="utf-8").read() for f in ("README.md", "index.html")), "aviso de teste nas duas apresentações" if not pj["aberto"] else "sem aviso de teste")
sys.exit(f"{falhas} falhas" if falhas else 0)
