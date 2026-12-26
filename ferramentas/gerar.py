"""Gera os arquivos públicos a partir de uma edição mensal conferida.

Uso, a partir da raiz do repositório:
  python3 ferramentas/gerar.py --edicao PASTA_DA_EDICAO [--previa PASTA]

  Antes, rode ferramentas/fotos.py com a mesma edição, para as fotos acompanharem as trocas.

  --edicao   pasta com prefeitos-em-exercicio-EDICAO.csv, mudancas-EDICAO.csv, saidas-EDICAO.csv e edicao.json
  --previa   grava também a página num arquivo só (index-unico.html), que abre sem internet

Grava:
  dados/atual/       a última edição em CSV, Excel e Parquet, sempre com o mesmo endereço; trocas.csv (só as cidades em que não governa quem
                     venceu em 2024), saidas.csv (quem saiu, quando e por quê), partidos.csv (prefeitos por estado e partido) e uf/SIGLA.json (um arquivo por estado, para sites e aplicativos)
  dados/edicoes/     cada edição em CSV, que não muda depois de entregue
  dados/dicionario.csv, datapackage.json, CITATION.cff, .zenodo.json, README.md, index.html e pagina/dados.json

Nome, responsável, contato, licença e DOI ficam em projeto.json. Com "divulgado": false, a página pede aos buscadores para não a mostrarem.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLUNAS = [
    ("ibge", "string", "Código do município no IBGE, com sete dígitos. Leia como texto."),
    ("municipio", "string", "Nome do município, segundo o IBGE."),
    ("uf", "string", "Sigla do estado."),
    ("populacao", "integer", "População estimada pelo IBGE."),
    ("prefeito", "string", "Nome completo de quem está no cargo. Vazio quando a situação é \"a confirmar\"."),
    ("nome_de_urna", "string", "Nome usado na urna, quando a pessoa concorreu em 2024."),
    ("situacao", "string", "Como chegou ao cargo: eleito em 2024, eleito em eleição suplementar, vice que assumiu, vice em exercício, interino, assumiu o cargo ou a confirmar."),
    ("desde", "string", "Data (AAAA-MM-DD) ou mês (AAAA-MM) da posse, quando a fonte informa. Vazio para quem está no cargo desde 01/01/2025 e quando nenhuma fonte diz."),
    ("grau_de_prova", "string", "A: ato assinado no diário oficial, ou notícia ou ato lido, com data. B: dois cadastros públicos ou mais com o mesmo nome. C: um cadastro só. Vazio: a confirmar."),
    ("conferido_em", "date", "Data da prova mais nova."),
    ("fontes", "string", "O que confirma o nome, com a data de cada fonte, separados por \" | \"."),
    ("enderecos", "string", "Endereço de cada fonte, na mesma ordem."),
    ("motivo_da_duvida", "string", "Por que o nome está a confirmar."),
    ("partido", "string", "Sigla mais recente encontrada para quem está no cargo. Leia sempre com a coluna partido_prova."),
    ("partido_prova", "string", "De onde vem a sigla. \"notícia ou ato\": filiação publicada, com endereço. \"registro do TSE\": lista de filiados, posto de direção no partido, contribuição como filiado ou candidatura em 2026; partido_fonte diz qual. \"eleição\": sigla em que concorreu, que pode ter mudado."),
    ("partido_fonte", "string", "Quem informou a sigla."),
    ("partido_data", "string", "Data da prova da sigla: publicação da notícia, data da lista de filiados, posse no posto, última contribuição ou eleição."),
    ("partido_endereco", "string", "Endereço da notícia ou do ato de filiação."),
    ("partido_duvida", "string", "Aviso de que a sigla pode ser outra: duas fontes discordam, ou a imprensa contou uma mudança em grupo no estado sem dizer os nomes. Traz a fonte e a data. Vazia nos demais casos."),
    ("eleito", "string", "Quem venceu a última eleição para prefeito, segundo o TSE."),
    ("partido_do_eleito", "string", "Partido do eleito na data da eleição."),
    ("eleito_em", "date", "Data da eleição."),
    ("vice_da_chapa", "string", "Vice eleito na mesma chapa."),
    ("partido_do_vice", "string", "Partido do vice na data da eleição."),
    ("sq_candidato", "string", "Número (SQ_CANDIDATO) da última candidatura de quem está no cargo, no registro do TSE, a qualquer cargo e com qualquer resultado. Leia como texto. Vazio quando a pessoa nunca concorreu ou o nome está a confirmar."),
    ("candidatura_ano", "integer", "Ano do arquivo de candidatos do TSE em que o número está. O número só é único junto com o ano. Eleição suplementar feita depois de 2024 fica no arquivo de 2024."),
    ("candidatura_cargo", "string", "Cargo que a pessoa disputou nessa candidatura."),
    ("candidatura_data", "date", "Data dessa eleição."),
]
COLUNAS_TROCAS = ["ibge", "municipio", "uf", "populacao", "eleito", "partido_do_eleito", "eleito_em", "prefeito", "partido", "partido_prova", "situacao", "desde", "grau_de_prova", "conferido_em", "fontes", "enderecos"]
COLUNAS_SAIDAS = [
    ("ibge", "string", "Código do município no IBGE, com sete dígitos. Leia como texto."),
    ("municipio", "string", "Nome do município, segundo o IBGE."),
    ("uf", "string", "Sigla do estado."),
    ("saiu", "string", "Quem deixou o cargo. A primeira linha de cada cidade é a de quem venceu em outubro de 2024. Se quem entrou no lugar também saiu, há outra linha."),
    ("partido", "string", "Partido na eleição em que a pessoa venceu, segundo o TSE."),
    ("motivo", "string", "Por que saiu: renúncia para concorrer em 2026, renúncia por outro motivo, morte, cassação pela Justiça Eleitoral, candidatura barrada pela Justiça Eleitoral, cassação pela Câmara Municipal, perda do mandato por condenação na Justiça, afastamento pela Justiça, licença ou motivo não encontrado."),
    ("pode_voltar", "string", "\"sim\" para licença e afastamento pela Justiça, que podem acabar."),
    ("saiu_em", "string", "Dia (AAAA-MM-DD) ou mês (AAAA-MM) da saída, segundo a fonte."),
    ("saiu_ate", "date", "Último dia possível da saída, quando não há data publicada: o prazo da renúncia de quem concorreu em 2026 (04/04/2026) ou a posse de quem assumiu, se veio antes."),
    ("tomou_posse", "string", "\"não\" para quem venceu e não chegou a assumir."),
    ("detalhe", "string", "O que mais a fonte diz, como a causa da cassação ou o prazo do afastamento."),
    ("fonte", "string", "Quem publicou."),
    ("endereco", "string", "Endereço da matéria, do ato ou dos dados abertos do TSE."),
    ("fonte_data", "date", "Data da publicação. Vazia quando a prova é o registro de candidatura no TSE."),
]
DA_SAIDA = [("saiu", "string", "Quem venceu em outubro de 2024 e deixou o cargo."), ("motivo_da_saida", "string", "Por que saiu. A fonte está em saidas.csv."),
            ("saiu_em", "string", "Dia ou mês da saída."), ("saiu_ate", "date", "Último dia possível da saída, quando não há data publicada.")]
COLUNAS_PARTIDOS = [
    ("uf", "string", "Sigla do estado."),
    ("partido", "string", "Sigla do partido de quem está no cargo. Vazia quando a sigla não foi encontrada."),
    ("prefeitos", "integer", "Cidades governadas por alguém do partido, só com nome confirmado."),
    ("com_prova_atual", "integer", "Dessas, em quantas a sigla vem de notícia, ato ou registro do TSE. Nas demais, só da eleição."),
    ("com_aviso", "integer", "Dessas, em quantas há aviso de que a sigla pode ser outra."),
    ("populacao", "integer", "População somada dessas cidades, estimada pelo IBGE."),
]
FONTES = [
    ("Tribunal Superior Eleitoral, dados abertos", "https://dadosabertos.tse.jus.br/"),
    ("Lista de filiados do TSE, na cópia publicada pela Base dos Dados", "https://basedosdados.org/dataset/e68b1cfd-ca29-4bdc-b687-424d9c59760e"),
    ("CadSUAS, Ministério do Desenvolvimento e Assistência Social", "https://aplicacoes.mds.gov.br/cadsuas/"),
    ("DigiSUS Gestor, Ministério da Saúde", "https://digisusgmp.saude.gov.br/"),
    ("Diários oficiais dos municípios", ""),
    ("Sites das prefeituras", ""),
    ("The GDELT Project", "https://www.gdeltproject.org/"),
    ("Imprensa, tribunais e partidos, com o endereço em cada linha", ""),
    ("IBGE", "https://www.ibge.gov.br/"),
]
UFS = {"AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia", "CE": "Ceará", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MG": "Minas Gerais",
       "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
       "RO": "Rondônia", "RR": "Roraima", "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo", "TO": "Tocantins"}
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
NOMES = [c for c, _, _ in COLUNAS]
INTEIROS = [c for c, t, _ in COLUNAS if t == "integer"]
FOTO_PREVIA = (120, 168)     # na página de um arquivo só as fotos vão embutidas, e por isso menores


def cam(*p):
    return os.path.join(RAIZ, *p)


def br(d):
    return "/".join(reversed(d.split("-"))) if d else ""


def mil(n):
    return f"{n:,}".replace(",", ".")


def pct(a, b):
    return f"{100 * a / b:.1f}".replace(".", ",") + "%"


def gravar(caminho, conteudo):
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8"))


def ler_csv(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def em_csv(linhas, colunas):
    f = io.StringIO()
    w = csv.DictWriter(f, colunas, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return f.getvalue()


def trocas(linhas, saidas):
    """Cidades em que não governa quem venceu em outubro de 2024, com o motivo da saída."""
    de = {}
    for s in saidas:
        de.setdefault(s["ibge"], {"saiu": s["saiu"], "motivo_da_saida": s["motivo"], "saiu_em": s["saiu_em"], "saiu_ate": s["saiu_ate"]})
    vazia = dict.fromkeys((c for c, _, _ in DA_SAIDA), "")
    return [x | de.get(x["ibge"], vazia) for x in linhas if x["situacao"] not in ("eleito em 2024", "a confirmar")]


def por_motivo(saidas):
    """[(motivo, cidades)]: cada cidade conta uma vez, pelo que tirou do cargo quem venceu em outubro de 2024."""
    primeiro = {}
    for s in saidas:
        primeiro.setdefault(s["ibge"], s["motivo"])
    soma = {}
    for m in primeiro.values():
        soma[m] = soma.get(m, 0) + 1
    return sorted(soma.items(), key=lambda kv: (kv[0] == "motivo não encontrado", -kv[1], kv[0]))


def por_partido(linhas):
    """Uma linha por estado e partido, da maior para a menor em cada estado."""
    soma = {}
    for x in linhas:
        if x["prefeito"]:
            s = soma.setdefault((x["uf"], x["partido"]), [0, 0, 0, 0])
            for i, n in enumerate((1, int(x["partido_prova"] in ("notícia ou ato", "registro do TSE")), int(bool(x["partido_duvida"])), int(x["populacao"] or 0))):
                s[i] += n
    return [dict(zip([c for c, _, _ in COLUNAS_PARTIDOS], (*k, *v))) for k, v in sorted(soma.items(), key=lambda kv: (kv[0][0], -kv[1][0], kv[0][1]))]


def em_json(linhas, edicao):
    """{UF: texto}: as mesmas colunas da planilha, com as fontes separadas em nome, data e endereço."""
    saida = {}
    for uf in UFS:
        cidades = []
        for x in linhas:
            if x["uf"] == uf:
                y = {c: (int(x[c]) if c in INTEIROS else x[c]) if x[c] else None for c in NOMES if c != "enderecos"}
                y["fontes"] = [dict(zip(("nome", "data", "endereco"), f)) for f in fontes_da_linha(x)]
                cidades.append(y)
        saida[uf] = json.dumps({"edicao": edicao["edicao"], "retrato_de": edicao["retrato_de"], "uf": uf, "cidades": cidades}, ensure_ascii=False, separators=(",", ":")) + "\n"
    return saida


def fontes_da_linha(x):
    """[(nome, data, endereço)] das fontes de uma linha."""
    r = []
    for n, e in zip(x["fontes"].split(" | ") if x["fontes"] else [], x["enderecos"].split(" | ") if x["enderecos"] else []):
        m = re.match(r"(.*) \((\d{4}-\d\d(?:-\d\d)?)\)$", n)
        r.append((m[1] if m else n, m[2] if m else "", e))
    return r


def excel(linhas, saidas, projeto, edicao, caminho):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    w = Workbook()
    a = w.active
    a.title = "Prefeitos"
    a.append(NOMES)
    for x in linhas:
        a.append([int(x[c]) if c in INTEIROS and x[c] else x[c] or None for c in NOMES])
    larguras = dict(ibge=10, municipio=26, uf=5, populacao=11, prefeito=36, nome_de_urna=26, situacao=26, desde=12, grau_de_prova=9, conferido_em=12, fontes=40, enderecos=30, motivo_da_duvida=36, partido=16, partido_prova=18, partido_fonte=30,
                    partido_data=12, partido_endereco=30, partido_duvida=36, eleito=36, partido_do_eleito=16, eleito_em=12, vice_da_chapa=36, partido_do_vice=16, sq_candidato=15, candidatura_ano=10, candidatura_cargo=18, candidatura_data=12,
                    saiu=36, motivo=40, motivo_da_saida=40, detalhe=50, fonte=30, endereco=40)
    for i, c in enumerate(NOMES, 1):
        z = a.cell(1, i)
        z.font, z.fill, z.alignment = Font(name="Arial", size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0A6B7E"), Alignment(vertical="center")
        a.column_dimensions[get_column_letter(i)].width = larguras[c]
    a.freeze_panes, a.auto_filter.ref = "C2", a.dimensions
    for titulo, colunas, dados in (("Trocas", COLUNAS_TROCAS + [c for c, _, _ in DA_SAIDA], trocas(linhas, saidas)), ("Saídas", [c for c, _, _ in COLUNAS_SAIDAS], saidas), ("Partidos", [c for c, _, _ in COLUNAS_PARTIDOS], por_partido(linhas))):
        b = w.create_sheet(titulo)
        b.append(colunas)
        for x in dados:
            b.append([int(x[c]) if c in INTEIROS and x[c] else x[c] if x[c] != "" else None for c in colunas])
        for i, c in enumerate(colunas, 1):
            z = b.cell(1, i)
            z.font, z.fill, z.alignment = Font(name="Arial", size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0A6B7E"), Alignment(vertical="center")
            b.column_dimensions[get_column_letter(i)].width = larguras.get(c, 16)
        b.freeze_panes, b.auto_filter.ref = "A2", b.dimensions
    d = w.create_sheet("Leia antes")
    d.column_dimensions["A"].width, d.column_dimensions["B"].width = 22, 110
    texto = [(projeto["nome"], ""), (f"Edição {edicao['edicao']}", f"Retrato de {br(edicao['retrato_de'])}"), ("", ""),
             ("Nome", "Linha \"a confirmar\" não traz nome. Não a complete com o eleito."), ("Partido", "Leia sempre com a coluna partido_prova. Quando ela diz \"eleição\", a sigla é a de 2024 e pode ter mudado."),
             ("", ""), ("Coluna", "O que traz")] + [(c, t) for c, _, t in COLUNAS] + [("", ""), ("Folha Saídas", "Quem saiu, quando e por quê, nas cidades em que não governa quem venceu em outubro de 2024")] + [(c, t) for c, _, t in COLUNAS_SAIDAS]
    for a1, b1 in texto:
        d.append([a1 or None, b1 or None])
    for r in d.iter_rows():
        for z in r:
            z.font, z.alignment = Font(name="Arial", size=10, bold=z.row in (1, 7)), Alignment(wrap_text=True, vertical="top")
    w.save(caminho)


def parquet(origem, destino):
    import duckdb
    tipos = {c: "INTEGER" if t == "integer" else "DATE" if t == "date" else "VARCHAR" for c, t, _ in COLUNAS}
    lit = lambda s: "'" + s.replace("'", "''") + "'"
    duckdb.sql(f"COPY (SELECT * FROM read_csv({lit(origem)}, header=true, delim=',', quote='\"', escape='\"', columns={json.dumps(tipos)})) TO {lit(destino)} (FORMAT parquet, COMPRESSION zstd)")


def fotos_prontas(linhas):
    """Cidades com a foto da mesma candidatura que a edição traz: foto de quem já saiu não vai para a página."""
    arq = cam("fotos", "origem.csv")
    if not os.path.exists(arq):
        return set()
    with open(arq, encoding="utf-8", newline="") as f:
        de = {x["ibge"]: (x["candidatura_ano"], x["sq_candidato"]) for x in csv.DictReader(f)}
    return {x["ibge"] for x in linhas if x["sq_candidato"] and de.get(x["ibge"]) == (x["candidatura_ano"], x["sq_candidato"]) and os.path.exists(cam("fotos", x["ibge"] + ".jpg"))}


def fotos_embutidas(ids):
    """{ibge: foto em AVIF, base64} para a página de um arquivo só."""
    from concurrent.futures import ThreadPoolExecutor

    from PIL import Image

    def uma(i):
        with Image.open(cam("fotos", i + ".jpg")) as im:
            f = io.BytesIO()
            im.resize(FOTO_PREVIA, Image.Resampling.LANCZOS).save(f, "AVIF", quality=42, speed=6)
        return i, base64.b64encode(f.getvalue()).decode()
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        return dict(ex.map(uma, sorted(ids)))


def da_pagina(linhas, saidas, edicao, projeto, mudancas, tamanhos, com_foto):
    """O mínimo para a página, com fontes e endereços repetidos guardados uma vez só."""
    tab, pos = [], {}

    def t(s):
        if s not in pos:
            pos[s] = len(tab)
            tab.append(s)
        return pos[s]
    saida = []
    for x in linhas:
        fontes = [[t(n), d, t(e)] for n, d, e in fontes_da_linha(x)]
        saida.append([x["ibge"], x["municipio"], x["uf"], int(x["populacao"] or 0), x["prefeito"], x["nome_de_urna"], t(x["situacao"]), x["desde"], x["grau_de_prova"], x["conferido_em"], fontes, x["motivo_da_duvida"],
                      x["partido"], t(x["partido_prova"]), t(x["partido_fonte"]), x["partido_data"], t(x["partido_endereco"]), x["eleito"], x["partido_do_eleito"], x["eleito_em"],
                      x["sq_candidato"], int(x["candidatura_ano"] or 0), t(x["candidatura_cargo"]), t(x["candidatura_data"]), int(x["ibge"] in com_foto), x["partido_duvida"]])
    c = edicao["cobertura"]
    fora = {}
    for s in saidas:
        fora.setdefault(s["ibge"], []).append([s["saiu"], s["partido"], t(s["motivo"]), int(s["pode_voltar"] == "sim"), s["saiu_em"], s["saiu_ate"], int(s["tomou_posse"] == "sim"), s["detalhe"], t(s["fonte"]), t(s["endereco"]), s["fonte_data"]])
    return {"edicao": edicao["edicao"], "retrato_de": edicao["retrato_de"], "aberto": projeto["aberto"], "cobertura": {k: c[k] for k in ("municipios", "confirmados", "a_confirmar", "graus", "partidos_por", "diarios_graus", "fora_do_eleito")},
            "mudancas": len(mudancas), "tamanhos": tamanhos, "ufs": UFS, "textos": tab,
            "campos": ["ibge", "municipio", "uf", "populacao", "prefeito", "urna", "situacao", "desde", "grau", "conferido", "fontes", "motivo", "partido", "prova", "partido_fonte", "partido_data", "partido_url", "eleito", "eleito_partido", "eleito_em",
                       "sq", "cand_ano", "cand_cargo", "cand_data", "foto", "duvida"],
            "campos_saida": ["nome", "partido", "motivo", "volta", "em", "ate", "posse", "detalhe", "fonte", "url", "data"], "saidas": fora, "motivos": por_motivo(saidas),
            "linhas": saida}


def siglas_da_amostra(c):
    """[certas, erradas] entre as siglas conferidas com matéria publicada depois da eleição."""
    return c.get("auditoria_partido") or [0, 0]


def tam(b):
    return f"{b / 1048576:.1f}".replace(".", ",") + " MB" if b >= 1048576 else f"{round(b / 1024)} KB"


def main():
    a = argparse.ArgumentParser(description="Arquivos públicos da base de prefeitos em exercício")
    a.add_argument("--edicao", required=True)
    a.add_argument("--previa")
    a.add_argument("--dia", action="store_true", help="retrato entre duas edições (ferramentas/diario.py): só muda dados/atual e a página")
    a = a.parse_args()
    with open(cam("projeto.json"), encoding="utf-8") as f:
        pj = json.load(f)
    with open(os.path.join(a.edicao, "edicao.json"), encoding="utf-8") as f:
        ed = json.load(f)
    nome, c = ed["edicao"], ed["cobertura"]
    linhas = ler_csv(os.path.join(a.edicao, f"prefeitos-em-exercicio-{nome}.csv"))
    mudancas = ler_csv(os.path.join(a.edicao, f"mudancas-{nome}.csv"))
    saidas = ler_csv(os.path.join(a.edicao, f"saidas-{nome}.csv"))
    if saidas and [n for n, _, _ in COLUNAS_SAIDAS] != list(saidas[0]):
        sys.exit("saidas.csv com colunas diferentes das descritas em COLUNAS_SAIDAS")
    if set(NOMES) != set(linhas[0]):
        sys.exit(f"Colunas diferentes do dicionário: {set(NOMES) ^ set(linhas[0])}")
    if pj["aberto"] and not (pj["responsavel"] and pj["contato"]):
        sys.exit("Para abrir, preencha responsavel e contato em projeto.json.")
    col_m = ["ibge", "municipio", "uf", "o_que_mudou", "antes", "depois", "desde", "grau_de_prova", "fontes", "enderecos"]

    # 1. dados: a edição que não muda e a cópia de endereço fixo
    pasta, atual = cam("dados", "edicoes", nome), cam("dados", "atual")
    texto = em_csv(linhas, NOMES)
    ja = os.path.join(pasta, f"prefeitos-{nome}.csv")
    if pj["aberto"] and os.path.exists(ja) and open(ja, encoding="utf-8").read() != texto:
        sys.exit(f"A edição {nome} já foi publicada com outro conteúdo. Edição entregue não se altera: gere uma revisão.")
    for d, sufixo in ((atual, ""),) if a.dia else ((pasta, f"-{nome}"), (atual, "")):
        gravar(os.path.join(d, f"prefeitos{sufixo}.csv"), texto)
        gravar(os.path.join(d, f"mudancas{sufixo}.csv"), em_csv(mudancas, col_m))
        gravar(os.path.join(d, f"saidas{sufixo}.csv"), em_csv(saidas, [n for n, _, _ in COLUNAS_SAIDAS]))
    excel(linhas, saidas, pj, ed, os.path.join(atual, "prefeitos.xlsx"))
    parquet(os.path.join(atual, "prefeitos.csv"), os.path.join(atual, "prefeitos.parquet"))
    gravar(os.path.join(atual, "trocas.csv"), em_csv(trocas(linhas, saidas), COLUNAS_TROCAS + [n for n, _, _ in DA_SAIDA]))
    gravar(os.path.join(atual, "partidos.csv"), em_csv(por_partido(linhas), [c for c, _, _ in COLUNAS_PARTIDOS]))
    for uf, texto_uf in em_json(linhas, ed).items():
        gravar(os.path.join(atual, "uf", f"{uf}.json"), texto_uf)
    resumo = {"edicao": nome, "retrato_de": ed["retrato_de"], "anterior": ed["anterior"], "municipios": c["municipios"], "confirmados": c["confirmados"], "a_confirmar": c["a_confirmar"], "graus": c["graus"],
              "partido_por_prova": {"notícia ou ato": c["partidos_por"].get("lido", 0), "registro do TSE": c["partidos_por"].get("tse", 0), "eleição": c["partidos_por"].get("eleicao", 0), "sem sigla": c["partidos_por"].get("nenhum", 0)},
              "partido_com_aviso": c.get("partido_em_duvida", 0), "partido_com_aviso_de_mudanca_em_grupo": c.get("partido_em_grupo", 0),
              "iguais_ao_diario_oficial": c["diarios_graus"], "amostra_lida_a_mao": c["auditoria_ultima"], "amostra_de_partido": siglas_da_amostra(c), "mudancas": len(mudancas), "saidas_por_motivo": dict(por_motivo(saidas))}
    for d in (atual,) if a.dia else (pasta, atual):
        soma = {n: hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest() for n in sorted(os.listdir(d)) if n != "edicao.json" and os.path.isfile(os.path.join(d, n))}
        gravar(os.path.join(d, "edicao.json"), json.dumps(resumo | {"sha256": soma}, ensure_ascii=False, indent=1) + "\n")
    dic = io.StringIO()
    w = csv.writer(dic, lineterminator="\n")
    w.writerows([("coluna", "tipo", "o_que_traz")] + COLUNAS)
    gravar(cam("dados", "dicionario.csv"), dic.getvalue())

    # 2. descrição para máquinas
    sem = lambda d: {k: v for k, v in d.items() if v not in ("", None, [])}
    quem = pj["responsavel"] or "A definir"
    descricao = (f"Quem está no cargo de prefeito em cada um dos {mil(c['municipios'])} municípios brasileiros que elegem prefeito, com partido, situação, grau de prova, fonte, endereço e data. Atualizada sempre que algo muda, com edição mensal para citar. Feita só com dados públicos.")
    chaves = ["prefeitos", "municípios", "Brasil", "partidos políticos", "eleições municipais", "dados abertos", "mayors", "Brazil", "open data"]
    gravar(cam("datapackage.json"), json.dumps({
        "name": "prefeitos-em-exercicio", "title": pj["nome"], "description": descricao, "version": nome, "created": ed["retrato_de"], "homepage": pj["pagina"], "keywords": chaves,
        "licenses": [{"name": pj["licenca"], "title": "Creative Commons Atribuição 4.0 Internacional", "path": "https://creativecommons.org/licenses/by/4.0/deed.pt-br"}],
        "sources": [sem({"title": t, "path": u}) for t, u in FONTES],
        "resources": [{"name": "prefeitos", "path": "dados/atual/prefeitos.csv", "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "bytes": os.path.getsize(os.path.join(atual, "prefeitos.csv")),
                       "schema": {"fields": [{"name": n, "type": t, "description": d} for n, t, d in COLUNAS], "primaryKey": "ibge", "missingValues": [""]}}] + [
            {"name": n, "path": f"dados/atual/{n}.csv", "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "bytes": os.path.getsize(os.path.join(atual, f"{n}.csv")),
             "schema": {"fields": [{"name": c, "type": t, "description": d} for c, t, d in campos], "primaryKey": chave, "missingValues": [""]}}
            for n, campos, chave in (("trocas", [x for c in COLUNAS_TROCAS for x in COLUNAS if x[0] == c] + DA_SAIDA, "ibge"), ("saidas", COLUNAS_SAIDAS, ["ibge", "saiu"]), ("partidos", COLUNAS_PARTIDOS, ["uf", "partido"]))]}, ensure_ascii=False, indent=1) + "\n")
    if not a.dia:      # a ficha de citação e a do Zenodo são da edição mensal, a que não muda
        gravar(cam(".zenodo.json"), json.dumps(sem({
            "title": f"{pj['nome']}: edição {nome}", "description": f"<p>{descricao}</p><p>{pj['nome_em_ingles']}: who currently holds the mayor's office in each Brazilian municipality, with party, evidence grade, source, link and date. Built from public data only, updated whenever something changes, with a monthly edition to cite.</p>",
            "upload_type": "dataset", "access_right": "open", "license": "cc-by-4.0", "language": "por", "version": nome, "publication_date": ed["retrato_de"], "creators": [{"name": quem}], "keywords": chaves}), ensure_ascii=False, indent=1) + "\n")
        gravar(cam("CITATION.cff"), "\n".join([x for x in (
            "cff-version: 1.2.0", 'message: "Se usar esta base, cite a edição."', "type: dataset", f"title: \"{pj['nome']}\"", "authors:", f"  - name: \"{quem}\"", f"version: \"{nome}\"", f"date-released: \"{ed['retrato_de']}\"",
            f"license: {pj['licenca']}", f"repository-code: \"https://github.com/{pj['repositorio']}\"", f"url: \"{pj['pagina']}\"", f"doi: {pj['doi']}" if pj["doi"] else "") if x]) + "\n")

    # 3. apresentação e página
    com_foto = fotos_prontas(linhas)
    p = resumo["partido_por_prova"]
    iguais, total = (sum(c["diarios_graus"].get(g, [0, 0])[i] for g in "BC") for i in (0, 1))
    ano, mes = nome[:4], int(nome[5:7])
    rotulo = f"Retrato de {br(ed['retrato_de'])}, posterior à edição {ed['anterior']}" if a.dia else f"Edição {nome}, retrato de {br(ed['retrato_de'])}"
    cita = f"{pj['nome']}. {rotulo}. {pj['responsavel'] + '. ' if pj['responsavel'] else ''}Disponível em: {'https://doi.org/' + pj['doi'] if pj['doi'] else pj['pagina']}."
    tamanhos = {e: tam(os.path.getsize(os.path.join(atual, f"prefeitos.{e}"))) for e in ("csv", "xlsx", "parquet")}
    ld = sem({"@context": "https://schema.org/", "@type": "Dataset", "name": pj["nome"], "alternateName": pj["nome_em_ingles"], "description": descricao, "url": pj["pagina"], "version": nome, "dateModified": ed["retrato_de"],
              "temporalCoverage": ed["retrato_de"], "spatialCoverage": {"@type": "Place", "name": "Brasil"}, "inLanguage": "pt-BR", "isAccessibleForFree": True, "license": "https://creativecommons.org/licenses/by/4.0/", "keywords": chaves,
              "creator": {"@type": "Person", "name": pj["responsavel"]} if pj["responsavel"] else None, "identifier": f"https://doi.org/{pj['doi']}" if pj["doi"] else None, "variableMeasured": NOMES,
              "distribution": [{"@type": "DataDownload", "encodingFormat": m, "contentUrl": f"{pj['pagina']}/dados/atual/prefeitos.{e}"} for e, m in
                               (("csv", "text/csv"), ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"), ("parquet", "application/vnd.apache.parquet"))]})
    com_prova = "com a cidade, o nome certo e uma prova com data: ato oficial, decisão ou notícia."
    correcao = lambda elo: "O endereço para correções será definido antes da abertura." if not pj["contato"] else \
        f"Escreva para {pj['contato']}, {com_prova}" if "@" in pj["contato"] else f"Use o {elo}, {com_prova} É preciso ter conta no GitHub."
    elos = {"README.md": f"[formulário de correção]({pj['contato']})", "index.html": f'<a href="{pj["contato"]}">formulário de correção</a>'}
    certas, lidas = c["auditoria_ultima"]
    siglas = siglas_da_amostra(c)
    amostra = (f"Todo mês, 40 cidades sorteadas são conferidas às cegas, em fonte de fora dos últimos 60 dias. Na última amostra, {certas} de {lidas} nomes achados estavam certos"
               + (f", e {siglas[0]} de {sum(siglas)} siglas de partido" if sum(siglas) else "") + "; nas outras cidades não havia fonte recente.") if lidas else ""
    valores = {
        "NOME": pj["nome"], "NOME_EN": pj["nome_em_ingles"], "EDICAO": nome, "ROTULO": rotulo, "RETRATO": br(ed["retrato_de"]), "MES": f"{MESES[mes - 1]} de {ano}", "MUNICIPIOS": mil(c["municipios"]), "CONFIRMADOS": mil(c["confirmados"]), "A_CONFIRMAR": mil(c["a_confirmar"]),
        "PCT_CONFIRMADOS": pct(c["confirmados"], c["municipios"]), "FORA": mil(c["fora_do_eleito"]), "GRAU_A": mil(c["graus"]["A"]), "GRAU_B": mil(c["graus"]["B"]), "GRAU_C": mil(c["graus"]["C"]),
        "DIARIO_B": "{} de {}".format(*map(mil, c["diarios_graus"].get("B", [0, 0]))), "DIARIO_C": "{} de {}".format(*map(mil, c["diarios_graus"].get("C", [0, 0]))), "IGUAIS": mil(iguais), "COMPARADOS": mil(total),
        "PCT_IGUAIS": pct(iguais, total), "P_LIDO": mil(p["notícia ou ato"]), "P_TSE": mil(p["registro do TSE"]), "P_ELEICAO": mil(p["eleição"]), "P_NENHUM": mil(p["sem sigla"]), "PCT_ELEICAO": pct(p["eleição"], c["municipios"]),
        "PAGINA": pj["pagina"], "REPOSITORIO": f"https://github.com/{pj['repositorio']}", "CITACAO": cita, "AMOSTRA": amostra, "DUVIDAS": mil(c.get("partido_em_duvida", 0)), "DEPOIS": mil(c.get("partido_depois_da_eleicao", 0)), "TAM_CSV": tamanhos["csv"], "TAM_XLSX": tamanhos["xlsx"], "TAM_PARQUET": tamanhos["parquet"], "DESCRICAO": descricao,
        "MOTIVOS": "\n".join(f"| {m[0].upper() + m[1:]} | {n} |" for m, n in por_motivo(saidas)), "SAIDAS": mil(len(saidas)), "COLUNAS_SAIDAS": "\n".join(f"| `{n}` | {d} |" for n, _, d in COLUNAS_SAIDAS),
        "N_COLUNAS": str(len(COLUNAS)), "FOTOS": mil(len(com_foto)), "AVISO": "" if pj["aberto"] else "Versão de teste, ainda não aberta ao público.", "COLUNAS": "\n".join(f"| `{n}` | {d} |" for n, _, d in COLUNAS), "JSONLD": json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c"),
        "ROBOS": "" if pj["aberto"] and pj.get("divulgado") else '<meta name="robots" content="noindex">'}
    for modelo in ("README.md", "index.html"):
        valores["CORRECAO"] = correcao(elos[modelo])
        with open(cam("modelos", modelo), encoding="utf-8") as f:
            s = f.read()
        s = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: valores[m[1]], s)
        gravar(cam(modelo), re.sub(r"\n{3,}", "\n\n", s))
    dados = json.dumps(da_pagina(linhas, saidas, ed, pj, mudancas, tamanhos, com_foto), ensure_ascii=False, separators=(",", ":"))
    gravar(cam("pagina", "dados.json"), dados)

    # 4. a mesma página num arquivo só
    if a.previa:
        b64 = lambda f: base64.b64encode(open(f, "rb").read()).decode()
        with open(cam("index.html"), encoding="utf-8") as f:
            s = f.read()
        with open(cam("pagina", "estilo.css"), encoding="utf-8") as f:
            css = re.sub(r"url\((geist[\w-]*\.woff2)\)", lambda m: f"url(data:font/woff2;base64,{b64(cam('pagina', m[1]))})", f.read())
        with open(cam("pagina", "pagina.js"), encoding="utf-8") as f:
            js = f.read()
        s = s.replace('<link rel="stylesheet" href="pagina/estilo.css">', f"<style>{css}</style>")
        fotos = json.dumps(fotos_embutidas(com_foto), separators=(",", ":"))
        s = s.replace('<script src="pagina/pagina.js"></script>', f'<script type="application/json" id="fotos">{fotos}</script>\n' + '<script type="application/json" id="dados">' + dados.replace("<", "\\u003c") + f"</script>\n<script>{js}</script>")
        tipo = {"csv": "text/csv", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "parquet": "application/octet-stream"}
        for e, m in tipo.items():
            s = s.replace(f'href="dados/atual/prefeitos.{e}"', f'href="data:{m};base64,{b64(os.path.join(atual, "prefeitos." + e))}"')
        gravar(os.path.join(a.previa, "index-unico.html"), s)
    print(f"Edição {nome}: {len(linhas)} municípios, {len(mudancas)} mudanças. Tamanhos: {tamanhos}. Página: {tam(len(dados.encode()))}. Fotos: {len(com_foto)}")


if __name__ == "__main__":
    main()
