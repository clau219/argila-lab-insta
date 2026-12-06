# -*- coding: utf-8 -*-
"""Gera marca/manual.png (painel da identidade no Instagram) e marca/exemplos/*.jpg.

    python -m agente.manual_marca
"""
from PIL import Image, ImageDraw

from . import marca as M
from . import renderizar as R
from .config import RAIZ

PASTA = RAIZ / "marca"


def painel():
    Wd, Hd = 2400, 4200
    img = Image.new("RGBA", (Wd, Hd), M.CREME + (255,))
    d = ImageDraw.Draw(img)
    X = 140

    # cabeçalho
    img.alpha_composite(M.sulcos(Wd, 300, 26, M.TERRACOTA, M.CREME), (0, 0))
    img.alpha_composite(M.degrade(Wd, 300, 0, 300, 255, M.CREME), (0, 0))
    M.rotulo(d, X, 330, "MANUAL DE IDENTIDADE  ·  INSTAGRAM", 30, M.TERRACOTA_ESC)
    M.texto_rico(d, X, 390, "argila lab: o *desenho técnico* do barro", 2000, 120, M.TINTA)
    M.texto_rico(d, X, 560, "Precisão de laboratório, gesto de quem trabalha o barro. Creme, grafite e terracota "
                 "como acento; o vaso em corte como símbolo.", 2000, 52, M.TINTA_2)

    # assinatura
    y = 790
    M.rotulo(d, X, y, "ASSINATURA E SÍMBOLO", 26, M.TINTA_2)
    M.assinatura(img, X, y + 80, 200, tagline=True)
    img.alpha_composite(M.simbolo(230, M.TERRACOTA), (X + 1180, y + 60))
    escuro = Image.new("RGBA", (300, 300), M.GRAFITE + (255,))
    s2 = M.simbolo(230, M.TERRACOTA, estilo="cheio")
    escuro.alpha_composite(s2, ((300 - s2.width) // 2, 20))
    img.alpha_composite(escuro, (X + 1500, y + 50))
    perfil_mini = Image.open(PASTA / "perfil.png").convert("RGBA").resize((300, 300))
    m = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 299, 299], fill=255)
    perfil_mini.putalpha(m)
    img.alpha_composite(perfil_mini, (X + 1840, y + 50))

    # cores
    y = 1180
    M.rotulo(d, X, y, "CORES (PROPORÇÃO: CREME 55 · GRAFITE 25 · TERRACOTA 12 · CLARO 8)", 26, M.TINTA_2)
    cores = [("Creme quente", M.CREME, "fundo, nunca branco"), ("Grafite", M.GRAFITE, "texto, traços"),
             ("Terracota", M.TERRACOTA, "acento, chamada"), ("Terracota claro", M.TERRACOTA_CLARO, "apoio"),
             ("Cinza técnico", M.CINZA, "texto secundário"), ("Linha auxiliar", M.LINHA_AUX, "eixos, filetes")]
    for i, (nome, cor, uso) in enumerate(cores):
        x = X + i * 355
        d.rounded_rectangle([x, y + 60, x + 320, y + 280], radius=12, fill=cor, outline=M.CREME_2, width=3)
        d.text((x, y + 300), nome, font=M.serifa(46), fill=M.TINTA)
        d.text((x, y + 360), "#%02X%02X%02X" % cor, font=M.sans(26, 500), fill=M.TINTA_2)
        d.text((x, y + 400), uso, font=M.sans(24, 400), fill=M.TINTA_2)

    # tipografia + selos + grafismos
    y = 1680
    M.rotulo(d, X, y, "TIPOGRAFIA E SELOS", 26, M.TINTA_2)
    M.texto_rico(d, X, y + 60, "Zilla Slab Light: títulos e texto, *ênfase* em terracota", 1300, 76, M.TINTA,
                 M.TERRACOTA_ESC)
    d.text((X, y + 250), "IBM Plex Mono: rótulos e medidas", font=M.sans(46, 400), fill=M.TINTA)
    M.rotulo(d, X, y + 340, M.TAGLINE, 28, M.TERRACOTA_ESC)
    xx = X
    for chave in ("rolo", "carimbo", "cortador", "molde", "embalagem"):
        w, _ = M.selo(d, xx, y + 410, M.LINHAS[chave]["nome"], M.cor_da_linha(chave), 22)
        xx += w + 22
    M.rotulo(d, X + 1520, y, "GRAFISMOS: SULCOS, ANÉIS, COTA", 26, M.TINTA_2)
    img.alpha_composite(M.sulcos(600, 170, 20, M.TERRACOTA, M.CREME), (X + 1520, y + 60))
    bloco = Image.new("RGBA", (600, 170), M.CREME + (255,))
    bloco.alpha_composite(M.aneis(600, 170, (600, 170), 34, M.CREME_2, 3))
    img.alpha_composite(bloco, (X + 1520, y + 250))
    M.cota(d, X + 1540, y + 470, 400, M.TERRACOTA_ESC, "R 40", 3, 24)

    # aplicações
    y = 2230
    M.rotulo(d, X, y, "APLICAÇÕES", 26, M.TINTA_2)
    ex = PASTA / "exemplos"
    linhas = [["reels-capa.jpg", "reels-cena.jpg", "reels-final.jpg", "story.jpg"],
              ["carrossel-capa.jpg", "carrossel-slide.jpg", "carrossel-final.jpg", "story-cartao.jpg"]]
    yy = y + 60
    for linha in linhas:
        x = X
        pecas = [Image.open(ex / nome).convert("RGBA") for nome in linha]
        h = min(860, int((Wd - 2 * X - 40 * (len(pecas) - 1)) / sum(p.width / p.height for p in pecas)))
        for p in pecas:
            w = int(p.width * h / p.height)
            M.colar_com_sombra(img, M.cartao_foto(p, w, h, 12), x, yy, 18, 60)
            x += w + 40
        yy += h + 60
    img.convert("RGB").save(PASTA / "manual.png", optimize=True)


def exemplos():
    ex = PASTA / "exemplos"
    ex.mkdir(parents=True, exist_ok=True)
    cenas = [{"midia": "rolo-polvo-textura-argila.jpg", "texto": "", "segundos": 2.5}]
    R.capa_reels(cenas, "Um polvo inteiro em *100 mm* de rolo", ex / "reels-capa.jpg")
    b = R.fundo_cartao(R.abrir_foto("rolo-renda-uso.jpg"), "Pressão igual, num só *sentido*", "rolo", 1)
    b.save(ex / "reels-cena.jpg", quality=92)
    R.cartela_final().save(ex / "reels-final.jpg", quality=92)
    R.slide_capa("carimbo-marca-argila-lab.jpg", "O logo do seu ateliê, em *relevo* na argila",
                 ex / "carrossel-capa.jpg", M.TERRACOTA_ESC)
    R.slide_interno("cortador-bolacha-geral.jpg", "Lâmina de *0,9 mm* para um corte limpo", ex / "carrossel-slide.jpg", 2, 6)
    R.slide_final(ex / "carrossel-final.jpg")
    R.story("rolo-polvo-cilindro.jpg", "Bom dia do ateliê: o polvo já está no *rolo*", ex)
    R.story("cartao", "Seque sua ferramenta à sombra: o PLA deforma acima de *55 °C*.", ex, "story-cartao",
            "Cuidado com o PLA")


def perfil():
    """Avatar 1080x1080 no padrão da foto atual do @argila_lab: vaso em dois tons sobre grafite."""
    img = Image.new("RGBA", (1080, 1080), M.GRAFITE + (255,))
    s = M.simbolo(560, (214, 91, 49), estilo="cheio", cor_2=(239, 154, 123))
    img.alpha_composite(s, ((1080 - s.width) // 2, (1080 - s.height) // 2))
    img.convert("RGB").save(PASTA / "perfil.png")


if __name__ == "__main__":
    perfil()
    exemplos()
    painel()
    print(f"ok: {PASTA / 'manual.png'}")
