"""Cópia fiel da página para um endereço que não busca nada de fora nem baixa arquivo, como um artefato do Claude.

Uso, a partir da raiz do repositório, depois de ferramentas/gerar.py ou de um git pull:
  python3 ferramentas/copia.py PASTA

A página, o estilo e os dados são os mesmos do site. Mudam três coisas, por causa de quem hospeda:
  - as 5.500 fotos vão juntas em folhas (fotos/r*.webp, para a ficha, e fotos/m*.webp, para a lista), para caber em 250 arquivos;
  - os arquivos para baixar apontam para o site, que os serve sempre no retrato mais novo;
  - "Baixar esta lista em CSV" vira "Copiar", quando quem hospeda não deixa salvar arquivo.
A posição de cada cidade nas folhas não depende das fotos: troca de prefeito muda só a folha dela.
"""
import json
import math
import os
import shutil
import sys

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RETRATO = (161, 225, 8, 5)       # largura, altura, colunas e linhas de cada folha
MINI = (60, 84, 10, 10)
PRIMEIRA = 50                    # a lista abre nas maiores cidades: as miniaturas delas ficam numa folha só
LIMITE = 250                     # arquivos

BUSCA = ("Página de dados abertos com o prefeito em exercício de cada município do Brasil. Busca por cidade ou nome, ficha com foto, partido, fonte e data, "
         "lista com filtros, quem saiu do cargo e por quê, e gráficos por estado e partido. Visual branco e sóbrio, com detalhes em azul-petróleo.")

JUNTO = """<script>
{
  // fotos em folhas: x.foto traz [folha do retrato, lugar, folha da miniatura, lugar]
  const GRADE = { retrato: ['r', 0, %d, %d], mini: ['m', 2, %d, %d] };
  window.paginaFoto((x, classe, rotulo) => {
    const [letra, i, colunas, linhas] = GRADE[classe], folha = x.foto[i], lugar = x.foto[i + 1];
    const h = 100 * (lugar %% colunas) / (colunas - 1), v = 100 * Math.floor(lugar / colunas) / (linhas - 1);
    return `<span class="${classe}" ${rotulo ? `role="img" aria-label="${rotulo}"` : 'aria-hidden="true"'} style="background:var(--tinta) url(fotos/${letra}${folha}.webp) ${h}%% ${v}%%/${colunas * 100}%% ${linhas * 100}%%"></span>`;
  });

  // a lista filtrada: copia; se quem hospeda deixa salvar arquivo, baixa
  const botao = document.getElementById('csv'), baixar = botao.textContent, copiar = 'Copiar esta lista em CSV';
  botao.textContent = copiar;
  window.paginaSalvar(async blob => {
    try { await navigator.clipboard.writeText((await blob.text()).replace(/^\\ufeff/, '')); botao.textContent = 'Lista copiada'; } catch { botao.textContent = 'Não foi possível copiar'; }
    setTimeout(() => { botao.textContent = copiar; }, 1800);
  });
  window.claude?.use?.('downloads').then(d => {
    if (!d) return;
    botao.textContent = baixar;
    window.paginaSalvar(async (blob, nome) => { try { await d.save({ filename: nome, data: blob }); } catch (e) { if (e.code !== 'declined') console.warn(e.code || e); } });
  }).catch(() => {});
}
</script>
""" % (RETRATO[2:] + MINI[2:])


def cam(*p):
    return os.path.join(RAIZ, *p)


def folha(caminho, lugares, grade, qualidade):
    """Grava uma folha de fotos: {lugar: ibge}. O tamanho é sempre o da folha cheia, para a conta da posição não mudar."""
    w, h, colunas, linhas = grade
    tela = Image.new("RGB", (w * colunas, h * linhas), "#F5F6F7")
    for lugar, ibge in lugares.items():
        with Image.open(cam("fotos", ibge + ".jpg")) as im:
            im = im.convert("RGB")
            tela.paste(im if im.size == (w, h) else im.resize((w, h), Image.LANCZOS), (lugar % colunas * w, lugar // colunas * h))
    tela.save(caminho, "WEBP", quality=qualidade, method=4)


def trocar(texto, de, para, vezes=1):
    if texto.count(de) < vezes:
        sys.exit(f"copia.py: não achei na página o trecho {de!r}")
    return texto.replace(de, para)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    saida = os.path.abspath(sys.argv[1])
    if os.path.exists(saida):
        shutil.rmtree(os.path.join(saida, "fotos"), ignore_errors=True)
    os.makedirs(os.path.join(saida, "fotos"), exist_ok=True)
    shutil.copytree(cam("pagina"), os.path.join(saida, "pagina"), dirs_exist_ok=True)

    with open(cam("projeto.json"), encoding="utf-8") as f:
        site = json.load(f)["pagina"].rstrip("/")
    with open(cam("pagina", "dados.json"), encoding="utf-8") as f:
        d = json.load(f)
    c = {n: i for i, n in enumerate(d["campos"])}
    linhas = d["linhas"]

    por_folha, por_mini = RETRATO[2] * RETRATO[3], MINI[2] * MINI[3]
    lugar = {l[c["ibge"]]: list(divmod(i, por_folha)) for i, l in enumerate(sorted(linhas, key=lambda l: l[c["ibge"]]))}
    grupos = {}
    for i, l in enumerate(sorted(linhas, key=lambda l: (-l[c["populacao"]], l[c["ibge"]]))):
        grupos.setdefault("" if i < PRIMEIRA else l[c["uf"]], []).append(l[c["ibge"]])
    n = 0
    for g in sorted(grupos):
        for i, ibge in enumerate(grupos[g]):
            lugar[ibge] += [n + i // por_mini, i % por_mini]
        n += math.ceil(len(grupos[g]) / por_mini)

    folhas = {}
    for l in linhas:
        ibge = l[c["ibge"]]
        if l[c["foto"]]:
            r, i, m, j = l[c["foto"]] = lugar[ibge]
            folhas.setdefault(("r", r), {})[i] = ibge
            folhas.setdefault(("m", m), {})[j] = ibge
    for (letra, k), lugares in folhas.items():
        folha(os.path.join(saida, "fotos", f"{letra}{k}.webp"), lugares, RETRATO if letra == "r" else MINI, 82 if letra == "r" else 78)
    with open(os.path.join(saida, "pagina", "dados.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))

    with open(cam("index.html"), encoding="utf-8") as f:
        s = f.read()
    s = trocar(s, "</title>\n", f'</title>\n<meta name="claude:search" content="{BUSCA}">\n')
    s = trocar(s, 'href="dados/', f'href="{site}/dados/', 3)
    s = trocar(s, '<script src="pagina/pagina.js"></script>\n', '<script src="pagina/pagina.js"></script>\n' + JUNTO)
    with open(os.path.join(saida, "index.html"), "w", encoding="utf-8") as f:
        f.write(s)

    arquivos = [os.path.join(p, a) for p, _, aa in os.walk(saida) for a in aa]
    if len(arquivos) > LIMITE:
        sys.exit(f"copia.py: {len(arquivos)} arquivos, acima de {LIMITE}")
    print(f"Cópia em {saida}: retrato de {d['retrato_de']}, {sum(bool(l[c['foto']]) for l in linhas)} fotos em {len(folhas)} folhas, "
          f"{len(arquivos)} arquivos, {sum(map(os.path.getsize, arquivos)) / 1e6:.1f} MB")


main()
