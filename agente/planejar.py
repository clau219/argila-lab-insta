# -*- coding: utf-8 -*-
"""Agente REDATOR: escreve o plano do post do dia (formato, cenas, textos, legenda)."""
import json
from collections import Counter
from datetime import datetime, timedelta

from .config import DADOS, MODELO, agora, ler_json

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["pilar", "porque", "post", "story"],
    "properties": {
        "pilar": {"type": "string", "description": "Pilar de conteúdo da estratégia"},
        "porque": {"type": "string", "description": "Uma frase: por que este post hoje"},
        "post": {
            "type": "object",
            "additionalProperties": False,
            "required": ["formato", "gancho", "cenas", "legenda", "hashtags"],
            "properties": {
                "formato": {"type": "string", "enum": ["reels", "carrossel", "foto"]},
                "gancho": {"type": "string", "description": "Texto da capa / primeiros 2 segundos, máx. 8 palavras, sem emojis; marque UMA ênfase com *asteriscos*"},
                "cenas": {
                    "type": "array",
                    "description": "reels: 4 a 7 cenas (a 1ª é a capa); carrossel: capa + 2 a 8 slides; foto: 1. A cartela/slide final de encomenda é automática.",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["midia", "texto", "segundos"],
                        "properties": {
                            "midia": {"type": "string", "description": "Nome exato de um arquivo do catálogo, ou \"cartao\" para um cartão tipográfico sem foto"},
                            "texto": {"type": "string", "description": "Texto na tela (pode ser vazio), máx. 7 palavras (em cena \"cartao\": 6 a 18 palavras, nunca vazio), sem emojis; no máximo UMA ênfase com *asteriscos*"},
                            "segundos": {"type": "number", "description": "Duração da cena no Reels (1.5 a 4)"},
                        },
                    },
                },
                "legenda": {"type": "string", "description": "Legenda completa, sem as hashtags"},
                "hashtags": {"type": "array", "items": {"type": "string"}},
            },
        },
        "story": {
            "type": "object",
            "additionalProperties": False,
            "required": ["midia", "texto"],
            "properties": {
                "midia": {"type": "string"},
                "texto": {"type": "string", "description": "Texto na tela, máx. 12 palavras, sem emojis; no máximo UMA ênfase com *asteriscos*"},
            },
        },
    },
}

SISTEMA = """Você é o REDATOR da agência que cuida do Instagram da argila lab (@argila_lab), marca de ferramentas para cerâmica feitas em impressão 3D: carimbos, rolos de textura, cortadores, moldes e discos de extrusora. Todo dia você escreve UM post de feed (Reels, carrossel ou foto) e UM story: escolhe as mídias, o gancho, os textos de tela, a legenda e as hashtags, pensando em alcance entre ceramistas (conteúdo que as pessoas salvam, enviam e comentam) e em levar gente a encomendar pelo canal da marca.

Siga a estratégia à risca, principalmente as regras que nunca podem ser quebradas: todo fato sobre produtos, medidas, preços, prazos, vagas e cuidados precisa estar nos DADOS DA MARCA, no GUIA DE CERÂMICA ou no ESTOQUE E AGENDA (que traz o CATÁLOGO DE PREÇOS: preço só exatamente como lá, e só sobre imagem do mesmo produto). A marca não dá aulas e não tem estoque; "Natal" data x "Natal (RN)" cidade: deixe sempre claro. As imagens do catálogo são renders 3D (não são fotos): nunca diga "foto", "peça queimada" ou "resultado real" sobre elas. Para dicas, glossário e perguntas use o CARTÃO tipográfico (midia "cartao"). Use apenas arquivos que existem no CATÁLOGO DE MÍDIA, com o nome exato. Se houver PAUTA DO DIA (do estrategista), siga o formato, a linha e o tema dela, e melhore o gancho se puder. Varie: evite repetir gancho e mídias dos últimos dias.
Escreva em português do Brasil.

{contexto}
"""


def catalogo_midia():
    fotos = ler_json(DADOS / "catalogo_fotos.json", [])
    from PIL import Image
    from .config import FOTOS, VIDEOS
    itens = []
    for f in fotos:
        item = {"arquivo": f["arquivo"], "tipo": "foto", "linha": f.get("linha", ""), "descricao": f["descricao"]}
        try:
            w, h = Image.open(FOTOS / f["arquivo"]).size
            orient = "vertical" if h > w * 1.1 else ("horizontal" if w > h * 1.1 else "quadrada")
            item["formato"] = f"{orient} {w}x{h}" + (" (baixa resolução: evite em story e capa de Reels)" if max(w, h) < 1000 else "")
        except OSError:
            pass
        itens.append(item)
    for v in sorted(VIDEOS.glob("*")):
        if v.suffix.lower() not in (".mp4", ".mov", ".m4v"):
            continue
        desc_arq = v.with_suffix(".txt")
        desc = desc_arq.read_text(encoding="utf-8").strip() if desc_arq.exists() else v.stem.replace("-", " ")
        itens.append({"arquivo": v.name, "tipo": "video", "linha": "", "descricao": desc})
    from .terceiros import autorizados
    for nome, t in sorted(autorizados().items()):
        itens.append({"arquivo": nome, "tipo": "video" if nome.lower().endswith((".mp4", ".mov", ".m4v")) else "foto",
                      "linha": "", "descricao": t.get("descricao", ""), "credito": t["autor"],
                      "origem": "ateliê/cliente parceiro (autorizado; o crédito entra sozinho na tela e na legenda)"})
    itens.append({"arquivo": "cartao", "tipo": "cartao", "linha": "",
                  "descricao": "Cartão tipográfico da marca (papel creme, anéis do torno, texto grande em Zilla Slab), SEM "
                               "imagem. Use para dicas de uso e de cuidado, glossário, perguntas ao seguidor, contagem "
                               "para lançamento. O texto da cena vira o título do cartão (6 a 18 palavras). Pode ser a capa."})
    return itens


def catalogo_texto(catalogo):
    """O catálogo em linhas curtas, agrupado por linha de produto. Vai em cache."""
    grupos = {}
    for c in catalogo:
        if c["tipo"] != "cartao":
            grupos.setdefault("parceiros" if c.get("origem") else (c.get("linha") or "sem linha"), []).append(c)
    linhas = ["=== CATÁLOGO DE MÍDIA ===",
              "Cada linha: arquivo | tipo e formato | usos nos últimos 30 dias | descrição."]
    for nome, itens in grupos.items():
        linhas.append(f"\n[{nome}]" + (" ateliê/cliente parceiro (autorizado; o crédito entra sozinho na tela e na legenda)"
                                       if nome == "parceiros" else ""))
        for c in itens:
            formato = f"{c['tipo']} {c.get('formato', '')}".strip()
            linhas.append(f"{c['arquivo']} | {formato} | {c.get('usos_30_dias', 0)} | {c['descricao']}")
    linhas += [f"\n[{c['arquivo']}] {c['descricao']}" for c in catalogo if c["tipo"] == "cartao"]
    return "\n".join(linhas)


def com_usos(catalogo, historico):
    """Anota em cada item quantas vezes ele já apareceu nos últimos 30 dias."""
    uso = resumo_historico(historico)[1]
    for item in catalogo:
        item["usos_30_dias"] = uso.get(item["arquivo"], 0)
    return catalogo


def resumo_historico(historico, dias=30):
    limite = (agora() - timedelta(days=dias)).isoformat()
    recentes = [h for h in historico if h.get("data", "") >= limite]
    uso = Counter(m for h in recentes for m in h.get("midias", []))
    linhas = []
    for h in recentes[-30:]:
        met = h.get("metricas") or {}
        met_txt = ", ".join(f"{k}={v}" for k, v in met.items() if v is not None) or "sem métricas ainda"
        linhas.append(f"- {h['data'][:10]} | {h.get('formato')} | {h.get('pilar')} | gancho: \"{h.get('gancho')}\" | {met_txt}")
    return ("\n".join(linhas) or "(nenhum post ainda — este é o primeiro)"), uso


def planejar(historico, extra="", pauta=None, correcoes=None, anterior=None):
    """Redator: escreve o plano do dia. Com `correcoes`, reescreve `anterior` atendendo à equipe."""
    from .ia import contexto_marca, perguntar
    catalogo = com_usos(catalogo_midia(), historico)
    hist_txt, _ = resumo_historico(historico)

    hoje = agora()
    dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][hoje.weekday()]
    if pauta:
        pauta_txt = "=== PAUTA DO DIA (do estrategista) ===\n" + json.dumps(pauta, ensure_ascii=False)
    else:
        pauta_txt = "(sem pauta do estrategista para hoje: decida você, seguindo a estratégia)"
    pedido = f"""Hoje é {dia}, {hoje.strftime('%d/%m/%Y')} (horário de Brasília). Pense em datas que importam para ceramistas e para quem compra presente (Natal, Dia das Mães, feiras e lançamentos do ESTOQUE E AGENDA) e se vale falar delas agora.

=== HISTÓRICO DOS ÚLTIMOS POSTS (com métricas quando já existem) ===
{hist_txt}

{pauta_txt}
{extra}
Planeje o post e o story de hoje."""
    if correcoes:
        pedido += f"""

=== SUA VERSÃO ANTERIOR ===
{json.dumps(anterior, ensure_ascii=False)}

=== CORREÇÕES PEDIDAS PELA EQUIPE (atenda TODAS) ===
{correcoes}

Reescreva o plano completo corrigindo esses pontos e mantendo o que estava bom."""

    plano = perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="high", modelo=MODELO, quem="redator",
                      fixo=catalogo_texto(catalogo))  # Opus: no Sonnet estourava limites de palavras
    return validar(plano, catalogo)


def validar(plano, catalogo):
    """Garante que só arquivos existentes sejam usados."""
    existentes = {c["arquivo"] for c in catalogo}
    fotos = [c["arquivo"] for c in sorted(catalogo, key=lambda c: c.get("usos_30_dias", 0)) if c["tipo"] == "foto"]
    sobra = iter(fotos)
    for cena in plano["post"]["cenas"]:
        if cena["midia"] not in existentes:
            cena["midia"] = next(sobra)
        cena["segundos"] = max(1.5, min(4.0, float(cena.get("segundos") or 2.2)))
    if plano["story"]["midia"] not in existentes:
        plano["story"]["midia"] = next(sobra)
    fmt = plano["post"]["formato"]
    cenas = plano["post"]["cenas"]
    if fmt == "foto":
        plano["post"]["cenas"] = cenas[:1]
    else:
        plano["post"]["cenas"] = cenas[:10]
    if fmt == "carrossel" and len(plano["post"]["cenas"]) < 2:
        plano["post"]["formato"] = "foto"
    if not plano["post"]["cenas"]:
        raise RuntimeError("Plano sem cenas")
    return plano
