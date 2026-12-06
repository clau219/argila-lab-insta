# -*- coding: utf-8 -*-
"""Identidade visual "argila lab — ferramentas para cerâmica".

Fonte: manual de identidade (argila_lab_identidade_visual.md, fora do repositório) e o símbolo da foto de
perfil do @argila_lab (contorno medido em agente/vaso_contorno.txt).

- Cores: creme quente (fundo, nunca branco puro), grafite (texto), terracota (acento, chamada para ação),
  terracota claro (apoio), cinza técnico (texto secundário), linha auxiliar (eixos, filetes).
- Fontes: Zilla Slab Light (títulos e texto) e IBM Plex Mono (rótulos, medidas: caixa alta e tracking aberto).
- Símbolo: corte transversal de vaso (meia-seção cheia + meia-seção em traço, eixo tracejado).
- Grafismo: sulcos do torno (linhas finas e paralelas) e linha de cota, o registro de "desenho técnico".
- Selo por LINHA de produto, lido do prefixo do nome do arquivo (rolo-..., carimbo-..., cortador-...).

Tudo que é desenhado sai daqui, para que Reels, carrosséis, stories e o manual fiquem sempre iguais.
"""
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .config import DADOS, FONTES, ler_json

# ---------------- cores (manual de identidade, seção 5) ----------------
CREME = (250, 236, 231)        # #FAECE7 fundo
CREME_2 = (243, 222, 213)      # creme mais fundo (cartões, textura suave)
GRAFITE = (44, 44, 42)         # #2C2C2A texto, traços
CINZA = (95, 94, 90)           # #5F5E5A texto secundário
TERRACOTA = (216, 90, 48)      # #D85A30 acento, chamada para ação
TERRACOTA_ESC = (176, 70, 36)  # terracota para texto pequeno sobre creme (contraste)
TERRACOTA_CLARO = (240, 153, 123)  # #F0997B apoio, meios-tons
LINHA_AUX = (180, 178, 169)    # #B4B2A9 eixos, filetes
BRANCO = (255, 255, 255)

# nomes antigos usados pelo motor de renderização
AREIA, AREIA_2, TINTA, TINTA_2 = CREME, CREME_2, GRAFITE, CINZA

# ---------------- linhas de produto (selo) ----------------
# chave = prefixo do arquivo de mídia. "cor" = fundo do selo; "texto" = cor do texto do selo;
# "enfase" = cor da ênfase quando o texto está sobre creme.
LINHAS = {
    "rolo": {"nome": "Rolos de textura", "cor": TERRACOTA, "texto": BRANCO, "enfase": TERRACOTA_ESC},
    "carimbo": {"nome": "Carimbos", "cor": GRAFITE, "texto": CREME, "enfase": TERRACOTA_ESC},
    "cortador": {"nome": "Cortadores", "cor": CINZA, "texto": CREME, "enfase": TERRACOTA_ESC},
    "molde": {"nome": "Moldes", "cor": GRAFITE, "texto": CREME, "enfase": TERRACOTA_ESC},
    "extrusora": {"nome": "Extrusora", "cor": CINZA, "texto": CREME, "enfase": TERRACOTA_ESC},
    "embalagem": {"nome": "Embalagem", "cor": TERRACOTA_CLARO, "texto": GRAFITE, "enfase": TERRACOTA_ESC},
}

_dados = ler_json(DADOS / "marca.json", {}) or {}
_contato = _dados.get("contato", {})
MARCA = "argila lab"                              # sempre em minúscula (voz da marca)
TAGLINE = "FERRAMENTAS PARA CERÂMICA"
LOCAL = TAGLINE                                   # rótulo padrão acima dos títulos
ARROBA = "@" + (_contato.get("instagram") or "argila_lab").lstrip("@")
WHATSAPP = _contato.get("whatsapp_exibicao") or ""   # vazio = pendente: a cartela usa o direct
CTA = _dados.get("cta", {}).get("cartela") or ("Encomendas pelo WhatsApp" if WHATSAPP else "Encomendas pelo direct")
CTA_CURTO = _dados.get("cta", {}).get("story") or ("encomendas pelo WhatsApp" if WHATSAPP else "encomendas pelo direct")


def linha_da_midia(nome):
    """rolo-polvo-montado.jpg -> 'rolo' (pelo prefixo do arquivo)."""
    pref = Path(nome or "").name.split("-")[0].lower()
    return pref if pref in LINHAS else ""


def cor_da_linha(chave, padrao=TERRACOTA):
    return LINHAS.get(chave, {}).get("cor", padrao)


def cor_texto_da_linha(chave, padrao=TERRACOTA_ESC):
    """Cor de ênfase/rótulo com contraste sobre creme."""
    return LINHAS.get(chave, {}).get("enfase", padrao)


# ---------------- fontes ----------------
_cache = {}


def _fonte(arquivo, tamanho):
    chave = (arquivo, tamanho)
    if chave not in _cache:
        _cache[chave] = ImageFont.truetype(str(FONTES / arquivo), tamanho)
    return _cache[chave]


def serifa(tamanho, peso=300, italico=False):
    """Zilla Slab Light (títulos e texto). A marca não usa itálico: a ênfase é a cor terracota."""
    return _fonte("Zilla_Slab_wght_300.woff2", int(tamanho))


def sans(tamanho, peso=400):
    """IBM Plex Mono (rótulos, medidas, apoio). peso >= 500 usa a Medium."""
    arq = "IBM_Plex_Mono_wght_500.woff2" if peso >= 500 else "IBM_Plex_Mono_wght_400.woff2"
    return _fonte(arq, int(tamanho))


mono = sans


# ---------------- texto ----------------
def sem_emoji(texto):
    limpo = "".join(ch for ch in (texto or "") if ord(ch) < 0x2190)
    return " ".join(limpo.split())


NBSP = " "  # espaço que não quebra linha


def _tokens(texto):
    """'Do arquivo à *argila*:' -> [('Do',F,F), ..., ('argila',T,F), (':',F,True)]
    O terceiro campo diz se o pedaço gruda no anterior (sem espaço entre eles)."""
    texto = sem_emoji(texto)
    texto = re.sub(r"(\(\d{2}\))\s+(?=\d)", lambda m: m.group(1) + NBSP, texto)  # telefone nunca quebra
    texto = re.sub(r"R\$\s+(?=\d)", "R$" + NBSP, texto)  # preço nunca quebra
    texto = re.sub(r"(\d)\s+(h|mm|cm|°C|g|ml)\b", lambda m: m.group(1) + NBSP + m.group(2), texto)  # 40 mm junto
    saida = []
    for m in re.finditer(r"\*([^*]+)\*|([^*]+)", texto):
        enf = m.group(1) is not None
        trecho = m.group(1) or m.group(2)
        inicio = m.start()
        antes_espaco = inicio == 0 or texto[inicio - 1].isspace()
        palavras = [w.replace(NBSP, " ") for w in re.split(r"[ \t\r\n]+", trecho) if w]
        for j, palavra in enumerate(palavras):
            colado = j == 0 and bool(saida) and not antes_espaco and not trecho[0].isspace()
            saida.append((palavra, enf, colado))
    return saida


def sem_marcacao(texto):
    return sem_emoji(texto).replace("*", "")


def texto_rico(d, x, y, texto, largura, tamanho, cor, cor_enfase=None, alinhar="esq",
               peso=300, entrelinha=1.08, desenhar=True, max_linhas=5):
    """Zilla Slab com *ênfase* em terracota. Devolve a altura usada."""
    f = serifa(tamanho)
    esp = d.textlength(" ", font=f)
    linhas, atual, w_atual = [], [], 0
    for palavra, enf, colado in _tokens(texto):
        w = d.textlength(palavra, font=f)
        if colado and atual:              # pontuação grudada na palavra anterior ("*argila*:")
            p, e, pw, colas = atual[-1]
            atual[-1] = (p, e, pw, colas + [(palavra, enf, w)])
            w_atual += w
            continue
        if atual and w_atual + esp + w > largura:
            linhas.append((atual, w_atual))
            atual, w_atual = [], 0
        w_atual += (esp if atual else 0) + w
        atual.append((palavra, enf, w, []))
    if atual:
        linhas.append((atual, w_atual))
    linhas = linhas[:max_linhas]
    alt = int(tamanho * entrelinha)
    if desenhar:
        for i, (pals, wl) in enumerate(linhas):
            cx = x + {"esq": 0, "centro": (largura - wl) / 2, "dir": largura - wl}[alinhar]
            for palavra, enf, w, cola in pals:
                d.text((cx, y + i * alt), palavra, font=f, fill=(cor_enfase or cor) if enf else cor)
                cx += w
                for cp, ce, cw in cola:
                    d.text((cx, y + i * alt), cp, font=f, fill=(cor_enfase or cor) if ce else cor)
                    cx += cw
                cx += esp
    return alt * len(linhas) + int(tamanho * 0.18)


def rotulo(d, x, y, texto, tamanho=28, cor=TERRACOTA_ESC, espacamento=0.2, peso=500, desenhar=True):
    """IBM Plex Mono em caixa alta com tracking aberto (manual: 15-25%). Devolve a largura."""
    f = sans(tamanho, peso)
    cx = x
    for ch in texto.upper():
        if desenhar:
            d.text((cx, y), ch, font=f, fill=cor)
        cx += d.textlength(ch, font=f) + tamanho * espacamento
    return cx - x - tamanho * espacamento


def selo(d, x, y, texto, cor, tamanho=26, cor_texto=None):
    """Etiqueta retangular (cantos pouco arredondados, registro técnico) com o nome da linha.
    Devolve (largura, altura)."""
    if cor_texto is None:
        cor_texto = next((l["texto"] for l in LINHAS.values() if l["cor"] == cor), CREME)
    w = rotulo(d, 0, 0, texto, tamanho, desenhar=False)
    pad_x, alt = int(tamanho * 0.8), int(tamanho * 1.9)
    d.rounded_rectangle([x, y, x + w + 2 * pad_x, y + alt], radius=int(tamanho * 0.25), fill=cor)
    rotulo(d, x + pad_x, y + (alt - tamanho * 1.3) / 2, texto, tamanho, cor_texto)
    return w + 2 * pad_x, alt


# ---------------- grafismos ----------------
def sulcos(w, h, passo=22, cor=TERRACOTA, fundo=None, espessura=None, ondulacao=0.18, semente=7):
    """Sulcos do torno: linhas horizontais finas e paralelas, levemente onduladas, como as marcas que
    os dedos deixam numa peça torneada. Devolve RGBA."""
    import random
    rnd = random.Random(semente)
    s = 3
    img = Image.new("RGBA", (w * s, h * s), fundo + (255,) if fundo else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    esp = int((espessura or max(2, passo * 0.28)) * s)
    y = passo * s * 0.5
    while y < h * s + passo * s:
        fase = rnd.random() * 6.28
        amp = passo * s * ondulacao * (0.6 + rnd.random() * 0.8)
        per = w * s * (0.6 + rnd.random() * 0.7)
        pts = [(xx, y + amp * math.sin(2 * math.pi * xx / per + fase)) for xx in range(0, w * s + 9, 8)]
        d.line(pts, fill=cor + (255,), width=esp, joint="curve")
        y += passo * s * (0.85 + rnd.random() * 0.3)
    return img.resize((w, h), Image.LANCZOS)


def aneis(w, h, centro, passo=46, cor=CREME_2, espessura=3):
    """Anéis concêntricos (vista de cima de uma peça no torno), para fundo em baixa opacidade."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = centro
    rmax = int(math.hypot(max(cx, w - cx), max(cy, h - cy))) + passo
    for r in range(passo, rmax, passo):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=cor + (255,), width=espessura)
    return img


def cota(d, x, y, largura, cor=TERRACOTA_ESC, texto="", espessura=3, tamanho=24):
    """Linha de cota de desenho técnico: filete com traços nas pontas e setas, medida em mono no meio."""
    x1 = x + largura
    d.line([(x, y), (x1, y)], fill=cor, width=espessura)
    t = max(10, tamanho * 0.55)
    for xx in (x, x1):
        d.line([(xx, y - t), (xx, y + t)], fill=cor, width=espessura)
    a = t * 0.8
    d.polygon([(x, y), (x + a * 1.6, y - a * 0.5), (x + a * 1.6, y + a * 0.5)], fill=cor)
    d.polygon([(x1, y), (x1 - a * 1.6, y - a * 0.5), (x1 - a * 1.6, y + a * 0.5)], fill=cor)
    if texto:
        f = sans(tamanho, 500)
        tw = d.textlength(texto, font=f)
        d.text((x + (largura - tw) / 2, y - tamanho * 1.55), texto, font=f, fill=cor)


def onda(d, x, y, largura, cor, amplitude=8, periodo=60, espessura=4):
    """Compatibilidade: na argila lab o filete decorativo é a linha de cota."""
    cota(d, x, y, largura, cor, espessura=max(2, espessura - 1), tamanho=max(16, amplitude * 3))


# ---------------- símbolo: corte transversal de vaso ----------------
def _contorno():
    linhas = (Path(__file__).with_name("vaso_contorno.txt")).read_text(encoding="utf-8").splitlines()
    pts = [tuple(map(float, p.split(","))) for l in linhas if l and not l.startswith("#") for p in l.split()]
    eixo = 543.5
    y0, y1 = pts[0][0], pts[-1][0]
    x0, x1 = min(p[1] for p in pts), max(p[2] for p in pts)
    esc = 1 / (y1 - y0)
    meio = (x0 + x1) / 2
    norm = [((y - y0) * esc, (xl - meio) * esc, (xr - meio) * esc) for y, xl, xr in pts]
    return norm, (eixo - meio) * esc, (x1 - x0) * esc


_VASO = None


def simbolo(tam, cor=TERRACOTA, fundo=None, estilo="corte", cor_2=None, eixo=True):
    """O vaso em corte, com altura `tam` px (largura proporcional, ~0,68 da altura).
    estilo="corte": metade esquerda cheia + metade direita em traço + eixo tracejado (versão do manual).
    estilo="cheio": duas metades cheias em dois tons (versão da foto de perfil).
    Devolve RGBA (fundo transparente, ou quadrado `fundo` se dado)."""
    global _VASO
    if _VASO is None:
        _VASO = _contorno()
    pts, ex, larg = _VASO
    s = 6
    H = tam * s
    pad = int(H * 0.08)
    W = int(larg * H) + 2 * pad
    img = Image.new("RGBA", (W, H + 2 * pad), fundo + (255,) if fundo else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W / 2
    P = lambda yy, xx: (cx + xx * H, pad + yy * H)
    ax = cx + ex * H
    esquerda = [P(y, xl) for y, xl, _ in pts]
    direita = [P(y, xr) for y, _, xr in pts]
    meio_esq = esquerda + [(ax, pad + pts[-1][0] * H), (ax, pad + pts[0][0] * H)]
    meio_dir = direita + [(ax, pad + pts[-1][0] * H), (ax, pad + pts[0][0] * H)]
    d.polygon(meio_esq, fill=cor)
    if estilo == "cheio":
        d.polygon(meio_dir, fill=cor_2 or TERRACOTA_CLARO)
    else:
        traco = max(2, int(H * 0.022))
        d.line(direita + [(ax, pad + pts[-1][0] * H)], fill=cor, width=traco, joint="curve")
        d.line([(ax, pad + pts[0][0] * H), direita[0]], fill=cor, width=traco)
        if eixo:
            yy, fim, seg = pad - H * 0.05, pad + H * 1.05, H * 0.045
            while yy < fim:
                d.line([(ax, yy), (ax, min(fim, yy + seg))], fill=cor_2 or cor, width=max(1, traco // 2))
                yy += seg * 1.8
    return img.resize((max(1, W // s), max(1, (H + 2 * pad) // s)), Image.LANCZOS)


def assinatura(img, x, y, tam=64, cor_texto=GRAFITE, cor=TERRACOTA, fundo_simbolo=None, mostrar_nome=True,
               tagline=False):
    """Símbolo + 'argila lab' (Zilla Slab Light, minúsculas) [+ tagline em mono]. `tam` = altura do símbolo.
    Devolve a largura."""
    simb = simbolo(tam, cor, estilo="cheio" if cor_texto != GRAFITE else "corte",
                   cor_2=TERRACOTA_CLARO if cor_texto != GRAFITE else None)
    img.alpha_composite(simb, (int(x), int(y - tam * 0.08)))
    if not mostrar_nome:
        return simb.width
    d = ImageDraw.Draw(img)
    f = serifa(int(tam * 0.74))
    tx = x + simb.width + tam * 0.22
    ty = y + tam * (0.02 if tagline else 0.2)
    d.text((tx, ty), MARCA, font=f, fill=cor_texto)
    w = d.textlength(MARCA, font=f)
    if tagline:
        rotulo(d, tx + 2, ty + tam * 0.98, TAGLINE, max(10, int(tam * 0.17)),
               cor if cor_texto == GRAFITE else cor_texto, 0.22)
    return tx + w - x


# ---------------- fotos ----------------
def tratar_foto(img):
    """Tratamento leve: renders e fotos de produto já vêm neutros; só um toque de contraste e calor."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    img = ImageEnhance.Contrast(img).enhance(1.04)
    img = ImageEnhance.Color(img).enhance(1.03)
    r, g, b = img.split()
    r = r.point(lambda v: min(255, int(v * 1.012 + 1)))
    b = b.point(lambda v: int(v * 0.985))
    return Image.merge("RGB", (r, g, b))


def recortar(img, w, h, centro=(0.5, 0.5)):
    return ImageOps.fit(img, (w, h), Image.LANCZOS, centering=centro)


def eh_paisagem(img):
    return img.width / img.height > 1.05


def degrade(w, h, y0, y1, alfa_max=170, cor=(28, 28, 26), topo=False):
    """Escurecimento suave para o texto respirar sobre a foto."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = Image.new("L", (1, h), 0)
    for y in range(h):
        t = (y - y0) / max(1, (y1 - y0))
        t = 1 - t if topo else t
        t = max(0.0, min(1.0, t))
        px.putpixel((0, y), int(alfa_max * (t ** 1.6)))
    camada.putalpha(px.resize((w, h)))
    base = Image.new("RGBA", (w, h), cor + (0,))
    base.putalpha(camada.getchannel("A"))
    return base


def texto_com_sombra(w, h, desenhar, raio=14, alfa=150):
    """Desenha numa camada própria e põe uma sombra difusa por trás (leitura sobre foto clara)."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    desenhar(ImageDraw.Draw(camada))
    a = camada.getchannel("A").filter(ImageFilter.GaussianBlur(raio)).point(lambda v: min(255, v * alfa // 255 * 2))
    out = Image.new("RGBA", (w, h), (28, 28, 26, 0))
    out.putalpha(a)
    out.alpha_composite(camada)
    return out


def sombra(img_rgba, raio=24, alfa=90, deslocar=(0, 10)):
    a = img_rgba.getchannel("A").filter(ImageFilter.GaussianBlur(raio))
    s = Image.new("RGBA", img_rgba.size, GRAFITE + (0,))
    s.putalpha(a.point(lambda v: v * alfa // 255))
    out = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    out.alpha_composite(s, deslocar)
    return out


def cartao_foto(foto, w, h, raio=18):
    """Foto com cantos levemente arredondados (RGBA). A marca é técnica: raio pequeno."""
    f = recortar(foto, w, h).convert("RGBA")
    m = Image.new("L", (w * 3, h * 3), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 3, h * 3], radius=raio * 3, fill=255)
    f.putalpha(m.resize((w, h), Image.LANCZOS))
    return f


def colar_com_sombra(base, peca, x, y, raio=26, alfa=70):
    pad = raio * 3
    tela = Image.new("RGBA", (peca.width + 2 * pad, peca.height + 2 * pad), (0, 0, 0, 0))
    tela.alpha_composite(peca, (pad, pad))
    base.alpha_composite(sombra(tela, raio, alfa), (int(x - pad), int(y - pad)))
    base.alpha_composite(peca, (int(x), int(y)))
