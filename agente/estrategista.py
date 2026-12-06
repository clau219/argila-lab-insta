# -*- coding: utf-8 -*-
"""Agente ESTRATEGISTA: monta a pauta dos próximos 7 dias em dados/pauta-semana.json.

    python -m agente.estrategista
"""
import json
import os
from datetime import date, timedelta

from .config import DADOS, HISTORICO, MODELO, agora, gravar_json, ler_json
from .ia import contexto_marca, perguntar
from .marca import LINHAS
from .planejar import catalogo_midia, resumo_historico

PAUTA = DADOS / "pauta-semana.json"
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["foco_da_semana", "dias"],
    "properties": {
        "foco_da_semana": {"type": "string", "description": "Uma ou duas frases: o objetivo da semana e por quê"},
        "dias": {
            "type": "array",
            "description": "Exatamente 7 itens, um por data, na ordem",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["data", "formato", "pilar", "linha", "tema", "gancho_sugerido", "midias_sugeridas", "porque"],
                "properties": {
                    "data": {"type": "string", "description": "AAAA-MM-DD"},
                    "formato": {"type": "string", "enum": ["reels", "carrossel", "foto"]},
                    "pilar": {"type": "string"},
                    "linha": {"type": "string", "enum": [*LINHAS, "marca"],
                              "description": "Linha de produto do post, ou 'marca' (bastidores, cuidados, quem faz)"},
                    "tema": {"type": "string", "description": "O assunto do post em uma frase"},
                    "gancho_sugerido": {"type": "string", "description": "Até 8 palavras, UMA ênfase com *asteriscos*"},
                    "midias_sugeridas": {"type": "array", "items": {"type": "string"},
                                         "description": "Arquivos do catálogo que combinam (o redator pode trocar)"},
                    "porque": {"type": "string"},
                },
            },
        },
    },
}

SISTEMA = """Você é o ESTRATEGISTA da agência que cuida do Instagram da argila lab (ferramentas para \
cerâmica feitas em impressão 3D). Toda segunda você monta a pauta dos próximos 7 dias, que o redator vai \
executar dia a dia.

Monte uma semana equilibrada e com intenção:
- siga o ritmo da estratégia (por semana: 4 Reels, 2 carrosséis, 1 foto única) e o rodízio de pilares;
- distribua as linhas de produto que têm mídia no catálogo; bastidores, cuidados e "quem faz" valem como "marca";
- pense no calendário: coleções em destaque (agora: Natal), lançamentos e feiras do ESTOQUE E AGENDA, Dia das Mães (presente para \
  quem faz cerâmica) devem ser anunciados 3 a 6 semanas antes; diga no "porque" quando um post serve a uma data;
- aprenda com as métricas e com os aprendizados do analista: repita o que trouxe alcance, salvamentos e \
  compartilhamentos; abandone o que não funcionou;
- evite repetir ganchos e mídias usados nas últimas semanas;
- só sugira fatos que estão nos DADOS e só arquivos que estão no CATÁLOGO.
Escreva em português do Brasil.

{contexto}
"""


def pauta_cobre_semana():
    """A pauta salva já cobre hoje e os próximos 6 dias (ex.: montada no domingo e apresentada aos sócios)?"""
    pauta = ler_json(PAUTA) or {}
    tem = {d.get("data") for d in pauta.get("dias", [])}
    hoje = agora().date()
    return all((hoje + timedelta(days=i)).isoformat() in tem for i in range(7))


def planejar_semana(inicio=None):
    """inicio: AAAA-MM-DD (ou variável PAUTA_INICIO); padrão = hoje."""
    inicio = inicio or os.environ.get("PAUTA_INICIO", "").strip()
    hoje = agora().date()
    comeco = date.fromisoformat(inicio) if inicio else hoje
    datas = [comeco + timedelta(days=i) for i in range(7)]
    historico = ler_json(HISTORICO, [])
    hist_txt, uso = resumo_historico(historico, dias=45)
    catalogo = catalogo_midia()
    for item in catalogo:
        item["usos_45_dias"] = uso.get(item["arquivo"], 0)
    lista = ", ".join(f"{d.isoformat()} ({DIAS[d.weekday()]})" for d in datas)
    pedido = f"""Hoje é {hoje.strftime('%d/%m/%Y')}. Monte a pauta para estas datas: {lista}.

=== CATÁLOGO DE MÍDIA ===
{json.dumps(catalogo, ensure_ascii=False)}

=== HISTÓRICO (últimos 45 dias, com métricas) ===
{hist_txt}"""
    pauta = perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="high", modelo=MODELO, quem="estrategista")
    pauta["criada_em"] = agora().isoformat()
    gravar_json(PAUTA, pauta)
    return pauta


def pauta_de_hoje():
    pauta = ler_json(PAUTA)
    if not pauta:
        return None
    hoje = agora().date().isoformat()
    return next((d for d in pauta.get("dias", []) if d.get("data") == hoje), None)


def em_markdown(pauta):
    linhas = [f"**Foco da semana:** {pauta['foco_da_semana']}", "",
              "| Data | Formato | Linha | Tema | Gancho |", "|---|---|---|---|---|"]
    for d in pauta["dias"]:
        linhas.append(f"| {d['data'][8:10]}/{d['data'][5:7]} | {d['formato']} | {d.get('linha', '')} | {d['tema']} | {d['gancho_sugerido']} |")
    return "\n".join(linhas)


if __name__ == "__main__":
    p = planejar_semana()
    print(em_markdown(p))
