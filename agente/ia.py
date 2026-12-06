# -*- coding: utf-8 -*-
"""Chamada comum ao Claude, usada por todos os agentes da agência."""
import base64
import io
import json
from pathlib import Path

import anthropic
from PIL import Image

from .config import DADOS, ESTRATEGIA, MODELO

_cliente = None


def cliente():
    global _cliente
    if _cliente is None:
        _cliente = anthropic.Anthropic()
    return _cliente


def _guia_conferido():
    """Só os itens do guia de cerâmica que você já conferiu (terceiro campo false)."""
    guia = json.loads((DADOS / "guia_ceramica.json").read_text(encoding="utf-8"))
    out = {}
    for secao, itens in guia.items():
        if secao.startswith("_") or not isinstance(itens, list):
            continue
        ok = [i[:2] for i in itens if isinstance(i, list) and len(i) >= 2 and not (len(i) > 2 and i[2])]
        if ok:
            out[secao] = ok
    return out


def contexto_marca():
    """Estratégia + dados da marca + guia de cerâmica + estoque + aprendizados: o 'briefing' que toda a equipe lê."""
    partes = ["=== ESTRATÉGIA ===\n" + ESTRATEGIA.read_text(encoding="utf-8"),
              "=== DADOS DA MARCA ===\n" + (DADOS / "marca.json").read_text(encoding="utf-8")]
    if (DADOS / "guia_ceramica.json").exists():
        partes.append("=== GUIA DE CERÂMICA (fatos conferidos sobre o ofício; só use o que está aqui) ===\n"
                      + json.dumps(_guia_conferido(), ensure_ascii=False, indent=1))
    from .estoque import texto as estoque
    partes.append("=== ESTOQUE E AGENDA (sob encomenda, prazo, entrega, coleções, CATÁLOGO DE PREÇOS) ===\n" + estoque())
    apr = DADOS / "aprendizados.md"
    if apr.exists():
        partes.append("=== APRENDIZADOS DO ANALISTA (últimas semanas) ===\n" + apr.read_text(encoding="utf-8"))
    return "\n\n".join(partes)


def imagem(caminho, lado=1280):
    """Bloco de imagem para o Claude ver (reduzida, JPEG)."""
    img = Image.open(caminho).convert("RGB")
    img.thumbnail((lado, lado))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.standard_b64encode(buf.getvalue()).decode()}}


def perguntar(sistema, conteudo, esquema=None, esforco="high", max_tokens=16000):
    """Uma chamada ao Claude. Com `esquema`, devolve o JSON já lido; sem, devolve o texto."""
    output_config = {"effort": esforco}
    if esquema:
        output_config["format"] = {"type": "json_schema", "schema": esquema}
    if isinstance(conteudo, str):
        conteudo = [{"type": "text", "text": conteudo}]
    resp = cliente().beta.messages.create(
        model=MODELO,
        max_tokens=max_tokens,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=sistema,
        output_config=output_config,
        messages=[{"role": "user", "content": conteudo}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"O modelo recusou o pedido: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Resposta cortada (max_tokens)")
    texto = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(texto) if esquema else texto.strip()
