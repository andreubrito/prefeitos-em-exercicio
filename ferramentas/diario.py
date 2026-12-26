"""Retrato do dia: entre duas edições mensais, refaz dados/atual e a página quando algo muda.

Uso, a partir da raiz do repositório:
  python3 ferramentas/diario.py --painel PASTA_DO_PAINEL [--de RECORTES] [--forcar]

  --painel   cópia do repositório da coleta (andreubrito/painel-governo), onde estão as regras e as conferências da edição
  --de       pasta ou endereço dos recortes do painel (padrão: o site publicado)
  --forcar   publica mesmo sem mudança

A coleta roda todo dia no painel e a base inteira sai em painel-governo.vercel.app/recortes. Este programa a lê, passa pelas mesmas
conferências da edição do mês e compara com o que está publicado. Só publica se mudou um prefeito, um partido, uma dúvida ou o motivo de uma saída, ou se
o retrato publicado tem uma semana: as datas de conferência mudam todo dia, e um envio por dia só por causa delas encheria o histórico.
Escreve em GITHUB_OUTPUT a frase do envio; sem mudança, não escreve nada. Conferência que falha encerra com erro, e nada muda.
"""
import argparse
import collections
import csv
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMPORTA = ("prefeito", "situacao", "partido", "partido_duvida")      # mudança em uma destas colunas publica na hora
PRAZO = 7                                                            # dias sem mudança até publicar só pelas datas novas


def ler_json(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return json.load(f)


def ler_csv(caminho, sep):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return {x["ibge"]: x for x in csv.DictReader(f, delimiter=sep)}


def ultima_edicao(pasta):
    return max(os.listdir(pasta), key=lambda n: (ler_json(pasta, n, "edicao.json")["retrato_de"], n))


def o_que_mudou(antes, agora):
    """{coluna: quantas cidades}, só das colunas que importam."""
    return collections.Counter(c for i, x in agora.items() for c in IMPORTA if antes[i][c] != x[c])


def saidas(caminho, sep):
    """Quem saiu, quando, por quê e onde está escrito, sem as colunas que só descrevem."""
    if not os.path.exists(caminho):         # retrato publicado antes de 26/12/2026, quando o arquivo nasceu
        return set()
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return {tuple(x[c] for c in ("ibge", "saiu", "motivo", "saiu_em", "saiu_ate", "endereco")) for x in csv.DictReader(f, delimiter=sep)}


def frase(dia, mudou):
    nomes = {"prefeito": ("prefeito", "prefeitos"), "partido": ("partido", "partidos"), "saída": ("saída", "saídas")}
    partes = [f"{mudou[c]} {nomes[c][mudou[c] > 1]}" for c in nomes if mudou[c]]
    return f"data: retrato de {dia[8:]}/{dia[5:7]}/{dia[:4]}" + (f", com mudança em {', '.join(partes)}" if partes else "")


def main():
    a = argparse.ArgumentParser(description="Retrato do dia da base de prefeitos em exercício")
    a.add_argument("--painel", required=True)
    a.add_argument("--de")
    a.add_argument("--forcar", action="store_true")
    a = a.parse_args()
    roda = lambda *c: subprocess.run([sys.executable, *c], check=True)
    edicoes, publicado = os.path.join(RAIZ, "dados", "edicoes"), ler_json(RAIZ, "dados", "atual", "edicao.json")
    with tempfile.TemporaryDirectory() as tmp:
        roda(os.path.join(a.painel, "ferramentas", "prefeitos", "edicao.py"), "--dia", "--saida", tmp, "--anterior", os.path.join(edicoes, ultima_edicao(edicoes)), *(("--de", os.path.abspath(a.de) if os.path.isdir(a.de) else a.de) if a.de else ()))
        dia = os.listdir(tmp)[0]
        idade = (dt.date.fromisoformat(dia) - dt.date.fromisoformat(publicado["retrato_de"])).days
        if idade <= 0 and not a.forcar:
            return print(f"O retrato do painel é de {dia}, e o publicado, de {publicado['retrato_de']}: nada a fazer.")
        mudou = o_que_mudou(ler_csv(os.path.join(RAIZ, "dados", "atual", "prefeitos.csv"), ","), ler_csv(os.path.join(tmp, dia, f"prefeitos-em-exercicio-{dia}.csv"), ";"))
        novas = {x[0] for x in saidas(os.path.join(RAIZ, "dados", "atual", "saidas.csv"), ",") ^ saidas(os.path.join(tmp, dia, f"saidas-{dia}.csv"), ";")}
        mudou |= collections.Counter({"saída": len(novas)} if novas else {})
        print(f"Desde o retrato de {publicado['retrato_de']}: {dict(mudou) or 'nenhuma mudança de prefeito, partido, dúvida ou motivo de saída'}")
        if not mudou and idade < PRAZO and not a.forcar:
            return print(f"Nada a publicar até o retrato completar {PRAZO} dias.")
        roda(os.path.join(RAIZ, "ferramentas", "fotos.py"), "--edicao", os.path.join(tmp, dia))
        roda(os.path.join(RAIZ, "ferramentas", "gerar.py"), "--edicao", os.path.join(tmp, dia), "--dia")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"frase={frase(dia, mudou)}\n")


if __name__ == "__main__":
    main()
