"""Baixa do TSE a foto de quem está no cargo de prefeito, a da última candidatura (colunas sq_candidato e candidatura_ano).

Uso, a partir da raiz do repositório:
  python3 ferramentas/fotos.py --edicao PASTA_DA_EDICAO [--segundos 900]

Fonte: dados abertos do TSE (dadosabertos.tse.jus.br, conjuntos "Candidatos - 2024" e "Candidatos - 2026"), licença Creative Commons Atribuição.
Cada estado é um .zip com F<UF><SQ_CANDIDATO>_div.jpg, de 161 x 225 pontos. O de São Paulo tem 2,3 GB, mas o servidor entrega em partes:
o programa lê o índice do .zip e depois só as fotos que faltam (testado em 24/12/2026).

Grava em fotos/:
  <ibge>.jpg      a foto, no tamanho do TSE, só regravada para pesar menos
  origem.csv      de que candidatura veio cada uma; é por ele que o programa sabe o que mudou
Cidade a confirmar, ou com foto de quem já saiu, fica sem arquivo. O que não couber no tempo entra na próxima vez.
"""
import argparse
import csv
import io
import json
import os
import re
import struct
import sys
import time
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageOps

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(RAIZ, "fotos")
ORIGEM = os.path.join(PASTA, "origem.csv")
CAMPOS = ["ibge", "candidatura_ano", "sq_candidato", "arquivo_do_tse"]
ENDERECO = "https://cdn.tse.jus.br/estatistica/sead/eleicoes/eleicoes{ano}/fotos/foto_cand{ano}_{uf}_div.zip"
TAMANHO, QUALIDADE = (161, 225), 80


def pedaco(url, de, ate):
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={de}-{ate}", "User-Agent": "prefeitos-em-exercicio"}), timeout=40) as r:
                if r.status != 206:
                    raise OSError(f"o servidor não entregou em partes ({r.status})")
                b = r.read()
                if len(b) != min(ate, int(r.headers["Content-Range"].rsplit("/", 1)[1]) - 1) - de + 1:
                    raise OSError("parte incompleta")
                return b, int(r.headers["Content-Range"].rsplit("/", 1)[1])
        except OSError:
            if n == 3:
                raise
            time.sleep(1.5 * (n + 1))


class Remoto(io.RawIOBase):
    """Arquivo do servidor lido em partes, para o zipfile achar o índice."""

    def __init__(self, url):
        self.url, self.pos, self.tamanho = url, 0, pedaco(url, 0, 0)[1]

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, n, de=0):
        self.pos = n + (0, self.pos, self.tamanho)[de]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.tamanho:
            return 0
        d, tamanho = pedaco(self.url, self.pos, min(self.pos + len(b), self.tamanho) - 1)
        if tamanho != self.tamanho:
            raise OSError("o arquivo mudou no servidor durante a leitura")
        b[:len(d)] = d
        self.pos += len(d)
        return len(d)


def indice(uf, ano):
    """{número da candidatura: item do .zip}"""
    url = ENDERECO.format(uf=uf, ano=ano)
    with zipfile.ZipFile(io.BufferedReader(Remoto(url), 1 << 21)) as z:
        return url, {m[1]: i for i in z.infolist() if (m := re.search(r"F[A-Z]{2}(\d+)_div\.", i.filename))}


def foto(url, item):
    b = pedaco(url, item.header_offset, item.header_offset + 30 + len(item.filename.encode()) + 256 + item.compress_size)[0]     # 256: folga para o campo extra
    nome, extra = struct.unpack("<HH", b[26:30])
    d = b[30 + nome + extra:30 + nome + extra + item.compress_size]
    d = zlib.decompress(d, -15) if item.compress_type == zipfile.ZIP_DEFLATED else d
    if zlib.crc32(d) != item.CRC:
        raise ValueError("a foto veio incompleta")
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(d))).convert("RGB")
    return ImageOps.fit(im, TAMANHO, method=Image.Resampling.LANCZOS, centering=(0.5, 0.2)) if im.size != TAMANHO else im


def ler(caminho, sep=","):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=sep))


def main():
    a = argparse.ArgumentParser(description="Fotos de quem está no cargo de prefeito")
    a.add_argument("--edicao", required=True)
    a.add_argument("--segundos", type=int, default=900)
    a = a.parse_args()
    fim = time.time() + a.segundos
    with open(os.path.join(a.edicao, "edicao.json"), encoding="utf-8") as f:
        nome = json.load(f)["edicao"]
    quer = {x["ibge"]: x for x in ler(os.path.join(a.edicao, f"prefeitos-em-exercicio-{nome}.csv"), ";") if x["sq_candidato"]}
    os.makedirs(PASTA, exist_ok=True)
    tem = {x["ibge"]: x for x in ler(ORIGEM)} if os.path.exists(ORIGEM) else {}
    igual = lambda i: i in tem and (tem[i]["candidatura_ano"], tem[i]["sq_candidato"]) == (quer[i]["candidatura_ano"], quer[i]["sq_candidato"]) and os.path.exists(os.path.join(PASTA, i + ".jpg"))
    pronto = {i: tem[i] for i in quer if igual(i)}
    for f in os.listdir(PASTA):                      # foto de quem já saiu não pode ficar no endereço da cidade
        if f.endswith(".jpg") and f[:-4] not in pronto:
            os.remove(os.path.join(PASTA, f))
    grupos, sem, falhas = {}, [], []
    for i, x in quer.items():
        if i not in pronto:
            grupos.setdefault((x["uf"], x["candidatura_ano"]), []).append(i)

    def uma(t):
        i, url, item = t
        if time.time() > fim:
            return i, url, "ficou para a próxima vez"
        try:
            foto(url, item).save(os.path.join(PASTA, i + ".jpg"), "JPEG", quality=QUALIDADE, optimize=True, progressive=True)
            return i, url, None
        except Exception as e:
            return i, url, f"{type(e).__name__}: {str(e)[:100]}"
    fila = []
    for (uf, ano), ids in sorted(grupos.items()):    # um índice de cada vez: o servidor troca pedaços quando vários são lidos juntos
        try:
            url, itens = indice(uf, ano)
        except Exception as e:
            falhas += [(i, f"índice de {uf}: {type(e).__name__}: {str(e)[:80]}") for i in ids]
            continue
        sem += [i for i in ids if quer[i]["sq_candidato"] not in itens]
        fila += [(i, url, itens[quer[i]["sq_candidato"]]) for i in ids if quer[i]["sq_candidato"] in itens]
    with ThreadPoolExecutor(32) as ex:
        for i, url, erro in ex.map(uma, fila):
            if erro:
                falhas.append((i, erro))
            else:
                pronto[i] = {"ibge": i, "candidatura_ano": quer[i]["candidatura_ano"], "sq_candidato": quer[i]["sq_candidato"], "arquivo_do_tse": url.rsplit("/", 1)[1]}
    with open(ORIGEM, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        w.writeheader()
        w.writerows(pronto[i] for i in sorted(pronto))
    print(f"{len(pronto)} fotos de {len(quer)} prefeitos com candidatura; {len(sem)} sem foto no TSE {sem[:5] or ''}; {len(falhas)} por baixar {falhas[:3] or ''}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
