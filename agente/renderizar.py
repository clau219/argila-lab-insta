# -*- coding: utf-8 -*-
"""Transforma o plano do dia em peças com a identidade "argila lab" (ver agente/marca.py).

- Reels 1080x1920: capa com painel creme + gancho em Zilla Slab e faixa de sulcos do torno na cor da linha;
  cenas com zoom lento, selo da linha de produto e legenda que sobe suave; imagens horizontais viram
  "cartão"; transições em fade; cartela final com a marca e o canal de encomendas.
- Carrossel 1080x1350: capa editorial, slides com cartão de legenda e contador, slide final de encomenda.
- Story 1080x1920: imagem + cartão creme com o texto.
"""
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from . import marca as M
from . import terceiros as T
from .config import FOTOS, MUSICA, VIDEOS

FPS = 30
W, H = 1080, 1920          # Reels / Story
FW, FH = 1080, 1350        # feed 4:5
MARGEM = 90
TRANSICAO = 0.35
FINAL_SEG = 2.8


# ---------------- utilidades ----------------
def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def rodar(args):
    r = subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-1500:]}")


def eh_video(nome):
    return Path(nome).suffix.lower() in (".mp4", ".mov", ".m4v")


def caminho(nome):
    if (T.PASTA / nome).is_file():
        return T.PASTA / nome
    return (VIDEOS if eh_video(nome) else FOTOS) / nome


def abrir_foto(nome, tmp=None):
    """Foto tratada (RGB). Para vídeo, usa um quadro do início."""
    if eh_video(nome):
        q = Path(tmp or tempfile.mkdtemp()) / "quadro.jpg"
        rodar(["-ss", 0.8, "-i", caminho(nome), "-frames:v", 1, q])
        return M.tratar_foto(Image.open(q))
    return M.tratar_foto(Image.open(caminho(nome)))


def vazio(w=W, h=H):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def desenhar_credito(img, autor, x=MARGEM, y=1560, escala=1):
    """Pílula discreta 'Vídeo: @autor' (crédito do criador que autorizou)."""
    if not autor:
        return img
    s = escala
    d = ImageDraw.Draw(img)
    f = M.sans(26 * s, 600)
    t = f"Imagens: {autor}"
    tw = d.textlength(t, font=f)
    pill = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([x, y, x + tw + 44 * s, y + 52 * s], radius=26 * s, fill=(20, 14, 10, 150))
    img.alpha_composite(pill)
    ImageDraw.Draw(img).text((x + 22 * s, y + 11 * s), t, font=f, fill=M.BRANCO)
    return img


def _ov_credito(ov_path, autor, tmp, i):
    if not autor:
        return ov_path
    base = Image.open(ov_path).convert("RGBA") if ov_path else vazio()
    destino = Path(tmp) / f"ovc{i}.png"
    desenhar_credito(base, autor).save(destino)
    return destino


# ---------------- cartão tipográfico (dica, glossário, pergunta: sem foto) ----------------
CARTAO = "cartao"


def eh_cartao(nome):
    return (nome or "").lower().startswith(CARTAO)


def fundo_tipografico(texto, w=W, h=H, rotulo=M.LOCAL, cor=M.TERRACOTA, escala=1, tam=None, rodape=True):
    """Papel creme, anéis do torno bem suaves, faixa de sulcos na cor no topo e o texto grande em Zilla Slab."""
    s = escala
    img = Image.new("RGBA", (w * s, h * s), M.CREME + (255,))
    img.alpha_composite(M.aneis(w * s, h * s, (int(w * s * 1.02), int(h * s * 1.02)), 44 * s, M.CREME_2, 3 * s))
    faixa = int(h * s * 0.13)
    img.alpha_composite(M.sulcos(w * s, faixa, 20 * s, cor, M.CREME), (0, 0))
    img.alpha_composite(M.degrade(w * s, faixa, 0, faixa, 255, M.CREME), (0, 0))
    d = ImageDraw.Draw(img)
    x, larg = MARGEM * s, (w - 2 * MARGEM) * s
    texto = M.sem_emoji(texto)
    tam = (tam or (112 if h > 1500 else 96)) * s
    alt = M.texto_rico(d, 0, 0, texto, larg, tam, M.TINTA, desenhar=False, max_linhas=7)
    while alt > h * s * 0.55 and tam > 56 * s:
        tam -= 6 * s
        alt = M.texto_rico(d, 0, 0, texto, larg, tam, M.TINTA, desenhar=False, max_linhas=7)
    y = max(faixa + 120 * s, (h * s - alt) // 2)
    cor_txt = M.TERRACOTA_ESC if cor in (M.TERRACOTA, M.TERRACOTA_CLARO) else cor
    M.rotulo(d, x, y - 80 * s, rotulo, 26 * s, cor_txt)
    M.texto_rico(d, x, y, texto, larg, tam, M.TINTA, M.TERRACOTA_ESC, max_linhas=7)
    M.cota(d, x, y + alt + 46 * s, 180 * s, M.LINHA_AUX, espessura=3 * s, tamanho=20 * s)
    if rodape:
        M.assinatura(img, x, h * s - 160 * s, 70 * s)
    return img.convert("RGB")


# ---------------- camadas do Reels ----------------
def painel_gancho(gancho, cor, w=W, cor_txt=None):
    """Painel creme no topo com o gancho. Devolve (RGBA w x H, altura do painel)."""
    cor_txt = cor_txt or cor
    ov = vazio(w)
    d = ImageDraw.Draw(ov)
    topo = 270                       # abaixo da interface do Instagram e dentro do recorte 3:4 da grade
    alt_g = M.texto_rico(d, 0, 0, gancho, w - 2 * MARGEM, 94, M.TINTA, desenhar=False, max_linhas=4)
    faixa = 54
    ph = topo + 46 + 26 + alt_g + 40
    d.rectangle([0, 0, w, ph], fill=M.CREME + (255,))
    M.rotulo(d, MARGEM, topo, M.LOCAL, 26, cor_txt)
    M.texto_rico(d, MARGEM, topo + 46 + 26, gancho, w - 2 * MARGEM, 94, M.TINTA, cor_txt, max_linhas=4)
    ov.alpha_composite(M.sulcos(w, faixa, 15, cor, M.CREME), (0, ph))
    return ov, ph + faixa


def legenda_sobre_foto(texto, linha, w=W):
    """Selo da linha de produto + legenda branca, alinhada à esquerda, acima da área dos botões."""
    ov = vazio(w)
    d = ImageDraw.Draw(ov)
    texto = M.sem_emoji(texto)
    larg = w - MARGEM - 170
    alt_t = M.texto_rico(d, 0, 0, texto, larg, 76, M.BRANCO, desenhar=False, max_linhas=3) if texto else 0
    base = 1470
    y = base - alt_t
    if texto:
        ov = M.texto_com_sombra(w, H, lambda dd: M.texto_rico(dd, MARGEM, y, texto, larg, 78, M.BRANCO,
                                                               M.TERRACOTA_CLARO, max_linhas=3))
        d = ImageDraw.Draw(ov)
    if linha:
        M.selo(d, MARGEM, y - 76, M.LINHAS[linha]["nome"], M.cor_da_linha(linha), 24)
    return ov


def fundo_foto_cheia(foto, escala=2, w=W, h=H):
    """Foto em tela cheia (2x para o zoom ficar liso) com degradê embaixo para a legenda."""
    big = M.recortar(foto, w * escala, h * escala).convert("RGBA")
    big.alpha_composite(M.degrade(w * escala, h * escala, int(h * escala * 0.38), h * escala, 205))
    return big.convert("RGB")


def fundo_cartao(foto, texto, linha, escala=2):
    """Imagem horizontal: cartão sobre creme com anéis do torno suaves + legenda escura."""
    cor = M.cor_da_linha(linha)
    s = escala
    img = Image.new("RGBA", (W * s, H * s), M.CREME + (255,))
    img.alpha_composite(M.aneis(W * s, H * s, (int(W * s * 0.5), int(H * s * 1.15)), 46 * s, M.CREME_2, 3 * s))
    cw = 940 * s
    ch = min(int(cw / (foto.width / foto.height)), 760 * s)
    x, y = (W * s - cw) // 2, 430 * s
    M.colar_com_sombra(img, M.cartao_foto(foto, cw, ch, 18 * s), x, y, 30 * s, 70)
    d = ImageDraw.Draw(img)
    ty = y + ch + 70 * s
    if linha:
        _, sh = M.selo(d, x, ty, M.LINHAS[linha]["nome"], cor, 24 * s)
        ty += sh + 30 * s
    if texto:
        M.texto_rico(d, x, ty, texto, cw, 76 * s, M.TINTA, M.cor_texto_da_linha(linha), max_linhas=3)
    return img.convert("RGB")


def cartela_final(cor=M.TERRACOTA, w=W, h=H, escala=1):
    """Cartela de encerramento: símbolo, assinatura, tagline e o canal de encomendas (dados/marca.json)."""
    s = escala
    img = Image.new("RGBA", (w * s, h * s), M.CREME + (255,))
    faixa = 520 * s
    img.alpha_composite(M.sulcos(w * s, faixa, 26 * s, cor, M.CREME), (0, 0))
    img.alpha_composite(M.degrade(w * s, faixa, 0, faixa, 255, M.CREME), (0, 0))
    d = ImageDraw.Draw(img)
    cx = w * s // 2
    tam = 230 * s
    simb = M.simbolo(tam, M.TERRACOTA)
    img.alpha_composite(simb, (cx - simb.width // 2, 520 * s))
    y = 520 * s + simb.height + 30 * s
    f = M.serifa(120 * s)
    d.text((cx - d.textlength(M.MARCA, font=f) / 2, y), M.MARCA, font=f, fill=M.TINTA)
    y += 160 * s
    lw = M.rotulo(d, 0, 0, M.TAGLINE, 26 * s, desenhar=False)
    M.rotulo(d, (w * s - lw) / 2, y, M.TAGLINE, 26 * s, M.TINTA_2)
    y += 110 * s
    fb = M.sans(38 * s, 500)
    bw = d.textlength(M.CTA, font=fb) + 110 * s
    d.rounded_rectangle([cx - bw / 2, y, cx + bw / 2, y + 104 * s], radius=14 * s, fill=M.TERRACOTA)
    d.text((cx - d.textlength(M.CTA, font=fb) / 2, y + 27 * s), M.CTA, font=fb, fill=M.BRANCO)
    y += 150 * s
    destaque = M.WHATSAPP or M.ARROBA
    f2 = M.serifa(72 * s)
    d.text((cx - d.textlength(destaque, font=f2) / 2, y), destaque, font=f2, fill=M.TINTA)
    y += 120 * s
    if M.WHATSAPP:
        f3 = M.sans(30 * s, 400)
        d.text((cx - d.textlength(M.ARROBA, font=f3) / 2, y), M.ARROBA, font=f3, fill=M.TINTA_2)
    return img.convert("RGB")


# ---------------- ffmpeg: partes e montagem ----------------
def _parte_imagem(fundo_png, seg, destino, idx, ov_estatico=None, ov_anim=None):
    frames = int(round(seg * FPS))
    zin = idx % 2 == 0
    z = f"1+0.07*on/{frames}" if zin else f"1.07-0.07*on/{frames}"
    entradas = ["-loop", "1", "-framerate", FPS, "-i", fundo_png]
    filtro = (f"[0:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
              f"setsar=1,format=yuv420p[bg]")
    filtro, entradas = _overlays(filtro, entradas, ov_estatico, ov_anim, seg, 1)
    rodar([*entradas, "-filter_complex", filtro, "-map", "[v]", "-frames:v", frames, "-r", FPS,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "18", "-an", destino])


def _parte_video(video, seg, destino, ov_estatico=None, ov_anim=None, inicio=0):
    frames = int(round(seg * FPS))
    entradas = ["-ss", inicio, "-t", seg + 0.5, "-i", video]
    filtro = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
              f"eq=contrast=1.04:saturation=1.08,setsar=1,format=yuv420p[bg]")
    filtro, entradas = _overlays(filtro, entradas, ov_estatico, ov_anim, seg, 1)
    rodar([*entradas, "-filter_complex", filtro, "-map", "[v]", "-frames:v", frames, "-r", FPS,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "18", "-an", destino])


def _overlays(filtro, entradas, ov_estatico, ov_anim, seg, n):
    atual = "bg"
    if ov_estatico:
        entradas += ["-loop", "1", "-framerate", FPS, "-t", seg + 0.5, "-i", ov_estatico]
        filtro += f";[{n}:v]format=rgba[os];[{atual}][os]overlay=0:0:format=auto[b{n}]"
        atual = f"b{n}"
        n += 1
    if ov_anim:
        # legenda entra com fade e sobe 36 px (0,25 s -> 0,75 s)
        entradas += ["-loop", "1", "-framerate", FPS, "-t", seg + 0.5, "-i", ov_anim]
        filtro += (f";[{n}:v]format=rgba,fade=t=in:st=0.25:d=0.5:alpha=1[oa];"
                   f"[{atual}][oa]overlay=x=0:y='36*pow(max(0,1-max(0,t-0.25)/0.5),2)':format=auto[b{n}]")
        atual = f"b{n}"
    filtro += f";[{atual}]format=yuv420p[v]"
    return filtro, entradas


def _juntar(partes, duracoes, destino):
    """Encadeia as partes com fade e põe o áudio (música ou silêncio)."""
    tmp = Path(destino).parent
    entradas, filtro = [], []
    for p in partes:
        entradas += ["-i", p]
    anterior, acum = "0:v", duracoes[0]
    for k in range(1, len(partes)):
        off = acum - k * TRANSICAO
        filtro.append(f"[{anterior}][{k}:v]xfade=transition=fade:duration={TRANSICAO}:offset={off:.3f}[x{k}]")
        anterior, acum = f"x{k}", acum + duracoes[k]
    total = sum(duracoes) - TRANSICAO * (len(partes) - 1)
    mudo = tmp / "_mudo.mp4"
    if len(partes) > 1:
        rodar([*entradas, "-filter_complex", ";".join(filtro), "-map", f"[{anterior}]", "-r", FPS,
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "19", mudo])
    else:
        shutil.copy(partes[0], mudo)
    musicas = [m for m in MUSICA.glob("*") if m.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")]
    if musicas:
        audio = ["-i", random.choice(musicas)]
        af = f"afade=t=in:d=0.4,afade=t=out:st={max(0, total - 1.5):.2f}:d=1.5"
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        af = "anull"
    rodar(["-i", mudo, *audio, "-map", "0:v", "-map", "1:a", "-af", af, "-t", f"{total:.2f}",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", destino])
    mudo.unlink(missing_ok=True)
    return total


def instantes(cenas):
    """Segundo do vídeo em que cada cena está inteira na tela, já com a legenda, e antes da transição de saída.
    Em reels() a cena k entra inteira na soma das durações anteriores e começa a sair TRANSICAO antes do fim."""
    saida, inicio = [], 0.0
    for c in cenas:
        seg = float(c["segundos"])
        saida.append(inicio + 0.75 * (seg - TRANSICAO))
        inicio += seg
    return saida


def reels(cenas, destino, gancho="", com_final=True):
    tmp = Path(tempfile.mkdtemp())
    partes, duracoes = [], []
    linha_principal = next((M.linha_da_midia(c["midia"]) for c in cenas if M.linha_da_midia(c["midia"])), "")
    cor_gancho = M.cor_da_linha(linha_principal)
    for i, c in enumerate(cenas):
        seg = float(c["segundos"]) + (TRANSICAO if i else 0)
        linha = M.linha_da_midia(c["midia"])
        parte = tmp / f"p{i}.mp4"
        ov_e = ov_a = None
        if eh_cartao(c["midia"]):
            fundo = tmp / f"bg{i}.png"
            txt = gancho if (i == 0 and gancho) else c["texto"]
            fundo_tipografico(txt, cor=cor_gancho, escala=2).save(fundo)
            _parte_imagem(fundo, seg, parte, i)
            partes.append(parte)
            duracoes.append(seg)
            continue
        if i == 0 and gancho:
            ov, _ = painel_gancho(gancho, cor_gancho, cor_txt=M.cor_texto_da_linha(linha_principal))
            ov_e = tmp / f"ove{i}.png"
            ov.save(ov_e)
        if eh_video(c["midia"]):
            if not (i == 0 and gancho):
                g = M.degrade(W, H, int(H * 0.38), H, 205)
                ov_e = tmp / f"ove{i}.png"
                g.save(ov_e)
                ov_a = tmp / f"ova{i}.png"
                legenda_sobre_foto(c["texto"], linha).save(ov_a)
            _parte_video(caminho(c["midia"]), seg, parte, _ov_credito(ov_e, T.credito(c["midia"]), tmp, i), ov_a)
        else:
            foto = abrir_foto(c["midia"])
            fundo = tmp / f"bg{i}.png"
            if i == 0 and gancho:
                M.recortar(foto, W * 2, H * 2).save(fundo)
            elif M.eh_paisagem(foto):
                fundo_cartao(foto, c["texto"], linha).save(fundo)
            else:
                fundo_foto_cheia(foto).save(fundo)
                ov_a = tmp / f"ova{i}.png"
                legenda_sobre_foto(c["texto"], linha).save(ov_a)
            _parte_imagem(fundo, seg, parte, i, _ov_credito(ov_e, T.credito(c["midia"]), tmp, i), ov_a)
        partes.append(parte)
        duracoes.append(seg)
    if com_final:
        fundo = tmp / "final.png"
        cartela_final(cor_gancho, escala=2).save(fundo)
        parte = tmp / "pfinal.mp4"
        _parte_imagem(fundo, FINAL_SEG + TRANSICAO, parte, 1)
        partes.append(parte)
        duracoes.append(FINAL_SEG + TRANSICAO)
    _juntar(partes, duracoes, destino)
    shutil.rmtree(tmp, ignore_errors=True)
    return destino


def capa_reels(cenas, gancho, destino):
    """Capa = primeiro quadro (foto + painel). O painel fica dentro do recorte 3:4 da grade."""
    primeira = cenas[0]["midia"]
    linha = next((M.linha_da_midia(c["midia"]) for c in cenas if M.linha_da_midia(c["midia"])), "")
    if eh_cartao(primeira):
        fundo_tipografico(gancho, cor=M.cor_da_linha(linha)).save(destino, quality=93)
        return
    base = M.recortar(abrir_foto(primeira), W, H).convert("RGBA")
    ov, _ = painel_gancho(gancho, M.cor_da_linha(linha), cor_txt=M.cor_texto_da_linha(linha))
    base.alpha_composite(ov)
    desenhar_credito(base, T.credito(primeira))
    base.convert("RGB").save(destino, quality=93)


# ---------------- feed (carrossel / foto) ----------------
def slide_capa(nome_foto, titulo, destino, cor, carrossel=True):
    if eh_cartao(nome_foto):
        img = fundo_tipografico(titulo, FW, FH, cor=cor, tam=112).convert("RGBA")
        if carrossel:
            d = ImageDraw.Draw(img)
            f = M.sans(28, 600)
            t = "arraste  >"
            d.text((FW - MARGEM + 10 - d.textlength(t, font=f), FH - 130), t, font=f, fill=M.TINTA_2)
        img.convert("RGB").save(destino, quality=93)
        return
    img = Image.new("RGBA", (FW, FH), M.CREME + (255,))
    d = ImageDraw.Draw(img)
    foto = abrir_foto(nome_foto)
    x, y, cw, ch = 60, 60, FW - 120, 760
    M.colar_com_sombra(img, M.cartao_foto(foto, cw, ch, 16), x, y, 24, 60)
    desenhar_credito(img, T.credito(nome_foto), x=x + 24, y=y + ch - 76)
    ty = y + ch + 54
    M.rotulo(d, MARGEM - 10, ty, M.LOCAL, 25, cor)
    M.texto_rico(d, MARGEM - 10, ty + 50, titulo, FW - 2 * MARGEM + 20, 80, M.TINTA, cor, max_linhas=3)
    M.assinatura(img, MARGEM - 10, FH - 116, 62)
    if carrossel:
        f = M.sans(28, 600)
        t = "arraste  >"
        d.text((FW - MARGEM + 10 - d.textlength(t, font=f), FH - 96), t, font=f, fill=M.TINTA_2)
    img.convert("RGB").save(destino, quality=93)


def slide_interno(nome_foto, texto, destino, n, total, cor_cartao=M.TERRACOTA):
    if eh_cartao(nome_foto):
        img = fundo_tipografico(texto, FW, FH, rotulo=f"{n}/{total}  ·  {M.LOCAL}", cor=cor_cartao, tam=92)
        img.save(destino, quality=93)
        return
    linha = M.linha_da_midia(nome_foto)
    cor = M.cor_da_linha(linha)
    foto = abrir_foto(nome_foto)
    img = M.recortar(foto, FW, FH).convert("RGBA")
    d = ImageDraw.Draw(img)
    # contador
    f = M.sans(26, 650)
    t = f"{n}/{total}"
    tw = d.textlength(t, font=f)
    d.rounded_rectangle([FW - 60 - tw - 40, 56, FW - 60, 56 + 54], radius=10, fill=M.CREME + (235,))
    d.text((FW - 60 - tw - 20, 68), t, font=f, fill=M.TINTA)
    texto = M.sem_emoji(texto)
    if texto or linha:
        larg = FW - 2 * 60 - 2 * 44
        alt_t = M.texto_rico(d, 0, 0, texto, larg, 60, M.TINTA, desenhar=False, max_linhas=3) if texto else 0
        alt_card = 44 + (62 if linha else 0) + alt_t + 34
        y0 = FH - 60 - alt_card
        card = Image.new("RGBA", (FW - 120, alt_card), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle([0, 0, FW - 121, alt_card - 1], radius=14, fill=M.CREME + (246,))
        M.colar_com_sombra(img, card, 60, y0, 22, 70)
        d = ImageDraw.Draw(img)
        yy = y0 + 40
        if linha:
            M.selo(d, 60 + 44, yy, M.LINHAS[linha]["nome"], cor, 21)
            yy += 62
        if texto:
            M.texto_rico(d, 60 + 44, yy, texto, larg, 60, M.TINTA, M.cor_texto_da_linha(linha), max_linhas=3)
    desenhar_credito(img, T.credito(nome_foto), x=60, y=56)
    img.convert("RGB").save(destino, quality=93)


def slide_final(destino, cor=M.TERRACOTA):
    """Slide de encomenda: a cartela vertical recortada em 4:5."""
    img = cartela_final(cor, FW, 1920, 1)
    # recorta a cartela vertical para 4:5 mantendo o miolo
    img = img.crop((0, 300, FW, 300 + FH))
    img.save(destino, quality=93)


# ---------------- story ----------------
def _rodape_story(d, x, y):
    f = M.sans(26, 400)
    t = f"{M.CTA_CURTO}  ·  {M.ARROBA}"
    d.text((x, y), t, font=f, fill=M.TINTA_2)


def story(nome, texto, pasta, arquivo="story", rotulo=""):
    if eh_cartao(nome):
        img = fundo_tipografico(texto, rotulo=(rotulo or M.LOCAL), rodape=False, tam=112).convert("RGBA")
        d = ImageDraw.Draw(img)
        M.assinatura(img, MARGEM, 1520, 70)
        _rodape_story(d, MARGEM, 1640)
        img.convert("RGB").save(pasta / f"{arquivo}.jpg", quality=93)
        return {"arquivo": f"{arquivo}.jpg", "video": False}
    linha = M.linha_da_midia(nome)
    cor = M.cor_texto_da_linha(linha)
    ov = vazio()
    d = ImageDraw.Draw(ov)
    texto = M.sem_emoji(texto)
    larg = W - 2 * 70 - 2 * 56
    alt_t = M.texto_rico(d, 0, 0, texto, larg, 72, M.TINTA, desenhar=False, max_linhas=4) if texto else 0
    alt_card = 56 + 48 + alt_t + 40 + 60 + 50
    y0 = 1640 - alt_card
    card = Image.new("RGBA", (W - 140, alt_card), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, W - 141, alt_card - 1], radius=16, fill=M.CREME + (248,))
    M.colar_com_sombra(ov, card, 70, y0, 26, 80)
    d = ImageDraw.Draw(ov)
    yy = y0 + 56
    M.rotulo(d, 70 + 56, yy, rotulo or (M.LINHAS[linha]["nome"] if linha else M.LOCAL), 24, cor)
    yy += 48
    if texto:
        M.texto_rico(d, 70 + 56, yy, texto, larg, 72, M.TINTA, cor, max_linhas=4)
    yy += alt_t + 30
    M.cota(d, 70 + 56, yy + 6, 110, M.LINHA_AUX, espessura=3, tamanho=18)
    _rodape_story(d, 70 + 56 + 140, yy - 10)
    # símbolo no topo (versão em dois tons, legível sobre a imagem escurecida)
    ov.alpha_composite(M.simbolo(96, M.TERRACOTA, estilo="cheio"), (70, 180))

    if eh_video(nome):
        tmp = Path(tempfile.mkdtemp())
        ovp = tmp / "ov.png"
        desenhar_credito(ov, T.credito(nome), y=320)
        ov.save(ovp)
        _parte_video(caminho(nome), 8, tmp / "s.mp4", ovp)
        _juntar([tmp / "s.mp4"], [8], pasta / f"{arquivo}.mp4")
        shutil.rmtree(tmp, ignore_errors=True)
        return {"arquivo": f"{arquivo}.mp4", "video": True}
    foto = abrir_foto(nome)
    if M.eh_paisagem(foto):   # imagem horizontal: cartão sobre creme, sem cortar o produto
        base = Image.new("RGBA", (W, H), M.CREME + (255,))
        base.alpha_composite(M.aneis(W, H, (W // 2, int(H * 1.1)), 46, M.CREME_2, 3))
        cw = W - 140
        ch = int(cw * foto.height / foto.width)
        M.colar_com_sombra(base, M.cartao_foto(foto, cw, ch, 16), 70, max(330, y0 - ch - 70), 26, 70)
        ov.paste(Image.new("RGBA", (300, 160), (0, 0, 0, 0)), (60, 170))  # tira o símbolo claro do topo
        base.alpha_composite(M.simbolo(96, M.TERRACOTA), (70, 180))
    else:
        base = M.recortar(foto, W, H).convert("RGBA")
        base.alpha_composite(M.degrade(W, H, 0, 420, 120, topo=True))
    base.alpha_composite(ov)
    desenhar_credito(base, T.credito(nome), y=320)
    base.convert("RGB").save(pasta / f"{arquivo}.jpg", quality=93)
    return {"arquivo": f"{arquivo}.jpg", "video": False}


# ---------------- tudo ----------------
def renderizar(plano, pasta):
    """Gera os arquivos do dia em `pasta` e devolve a lista do que publicar."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    post = plano["post"]
    cenas = post["cenas"]
    pecas = {"post": {"formato": post["formato"], "arquivos": []}, "story": {}}
    linha_principal = next((M.linha_da_midia(c["midia"]) for c in cenas if M.linha_da_midia(c["midia"])), "")
    cor = M.cor_texto_da_linha(linha_principal)

    if post["formato"] == "reels":
        reels(cenas, pasta / "reels.mp4", post["gancho"])
        capa_reels(cenas, post["gancho"], pasta / "capa.jpg")
        pecas["post"]["arquivos"] = ["reels.mp4"]
        pecas["post"]["capa"] = "capa.jpg"
    elif post["formato"] == "foto":
        slide_capa(cenas[0]["midia"], post["gancho"] or cenas[0]["texto"], pasta / "slide01.jpg", cor, carrossel=False)
        pecas["post"]["arquivos"] = ["slide01.jpg"]
    else:
        internas = cenas[1:9]                     # capa + até 8 internas + slide final = 10
        total = len(internas) + 2
        slide_capa(cenas[0]["midia"], post["gancho"], pasta / "slide01.jpg", cor)
        pecas["post"]["arquivos"].append("slide01.jpg")
        for i, c in enumerate(internas):
            nome = f"slide{i + 2:02d}.jpg"
            slide_interno(c["midia"], c["texto"], pasta / nome, i + 2, total, cor)
            pecas["post"]["arquivos"].append(nome)
        nome = f"slide{total:02d}.jpg"
        slide_final(pasta / nome, cor)
        pecas["post"]["arquivos"].append(nome)

    st = plano["story"]
    pecas["story"] = story(st["midia"], st["texto"], pasta)
    return pecas
