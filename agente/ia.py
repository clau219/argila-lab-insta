# -*- coding: utf-8 -*-
"""Chamada comum ao Claude, usada por todos os agentes da agência."""
import base64
import io
import json
from pathlib import Path

import anthropic
from PIL import Image

from .config import DADOS, ESTRATEGIA, MODELO_DIARIO, agora

USO = DADOS / "uso-api.jsonl"
# US$ por milhão de tokens: entrada, saída, cache lido, cache gravado (5 min)
PRECOS = {"opus-5-5": (4, 20, 0.20, 5), "sonnet-5-5": (2, 10, 0.10, 2.5)}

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


def imagem(caminho, lado=900):
    """Bloco de imagem para o Claude ver (reduzida, JPEG)."""
    img = Image.open(caminho).convert("RGB")
    img.thumbnail((lado, lado))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.standard_b64encode(buf.getvalue()).decode()}}


def _registrar_uso(modelo, uso, quem):
    """Uma linha no log do Actions e em dados/uso-api.jsonl (o analista e você podem somar o gasto)."""
    p = next((v for k, v in PRECOS.items() if k in modelo), PRECOS["opus-5-5"])
    ent = getattr(uso, "input_tokens", 0) or 0
    lido = getattr(uso, "cache_read_input_tokens", 0) or 0
    gravado = getattr(uso, "cache_creation_input_tokens", 0) or 0
    sai = getattr(uso, "output_tokens", 0) or 0
    usd = (ent * p[0] + sai * p[1] + lido * p[2] + gravado * p[3]) / 1e6
    linha = {"quando": agora().isoformat(timespec="seconds"), "quem": quem, "modelo": modelo, "entrada": ent,
             "cache_lido": lido, "cache_gravado": gravado, "saida": sai, "usd": round(usd, 4)}
    print(f"[uso] {quem} · {modelo} · entrada {ent} · cache lido {lido} · cache gravado {gravado} · saída {sai} · US$ {usd:.4f}")
    try:
        with open(USO, "a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + chr(10))
    except OSError:
        pass


def _sistema_em_blocos(sistema, fixo=""):
    """Briefing da marca primeiro, em cache: é o mesmo prefixo para redator, revisor e rodadas da mesma execução.
    `fixo` (o catálogo de mídia) é o segundo trecho em cache: só texto que não muda entre uma chamada e outra."""
    ctx = contexto_marca()
    blocos = []
    if ctx and ctx in sistema:
        sistema = sistema.replace(ctx, "(o briefing da marca está no bloco anterior)").strip()
        blocos.append({"type": "text", "text": ctx, "cache_control": {"type": "ephemeral"}})
    if fixo:
        blocos.append({"type": "text", "text": fixo, "cache_control": {"type": "ephemeral"}})
    return [*blocos, {"type": "text", "text": sistema}] if blocos else sistema


def perguntar(sistema, conteudo, esquema=None, esforco="medium", max_tokens=16000, modelo=None, quem="agente",
              fixo=""):
    """Uma chamada ao Claude. Com `esquema`, devolve o JSON já lido; sem, devolve o texto."""
    modelo = modelo or MODELO_DIARIO
    output_config = {"effort": esforco}
    if esquema:
        output_config["format"] = {"type": "json_schema", "schema": esquema}
    if isinstance(conteudo, str):
        conteudo = [{"type": "text", "text": conteudo}]
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if "opus" in modelo else {}
    resp = cliente().beta.messages.create(
        model=modelo,
        max_tokens=max_tokens,
        system=_sistema_em_blocos(sistema, fixo),
        output_config=output_config,
        messages=[{"role": "user", "content": conteudo}],
        **extra,
    )
    _registrar_uso(getattr(resp, "model", None) or modelo, resp.usage, quem)
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"O modelo recusou o pedido: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Resposta cortada (max_tokens)")
    texto = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(texto) if esquema else texto.strip()
