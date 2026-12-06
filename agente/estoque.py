# -*- coding: utf-8 -*-
"""Catálogo, prazos e datas da argila lab para a agência (substitui o calendário da agência original).

    python -m agente.estoque        # mostra o que a equipe vai ler hoje

- Não há estoque: tudo é sob encomenda (prazo e entrega em dados/marca.json).
- Preços: dados/catalogo_precos.json (extraídos dos catálogos em PDF do dono).
- Datas que mudam: dados/estoque.json (coleções em destaque, lançamentos, feiras). Depois de VALIDADE dias
  sem atualizar, a equipe deixa de falar de lançamentos e feiras; catálogo, prazo e entrega continuam valendo.
"""
import sys
from datetime import date

from .config import DADOS, agora, ler_json

VALIDADE = 30  # dias

_cache = None


def _precos():
    cat = ler_json(DADOS / "catalogo_precos.json") or {}
    itens = cat.get("itens", [])
    if not itens:
        return ["Catálogo de preços: vazio (não cite preço)."]
    linhas = [f"CATÁLOGO DE PREÇOS ({len(itens)} itens, extraído dos PDFs em {cat.get('extraido_em', '?')}). "
              "Use o preço EXATAMENTE como escrito; 'Sob consulta' = não cite valor."]
    secao = None
    for it in itens:
        if it.get("secao") != secao:
            secao = it.get("secao")
            linhas.append(f"[{secao}]")
        med = f" · {it['medidas']}" if it.get("medidas") else ""
        desc = "" if it["produto"].startswith("Rolo de Textura Cerâmica") else f" · {it.get('descricao', '')[:140]}"
        linhas.append(f"  - {it['produto']} · {it['preco']}{med}{desc}")
    return linhas


def texto():
    """Seção que toda a equipe lê (uma vez por execução)."""
    global _cache
    if _cache is not None:
        return _cache
    m = ler_json(DADOS / "marca.json") or {}
    e = ler_json(DADOS / "estoque.json") or {}
    linhas = [f"ESTOQUE: {m.get('estoque') or 'não informado'} Nunca diga 'pronta-entrega' nem 'últimas unidades'.",
              f"PRAZO DE PRODUÇÃO: {m.get('prazo_de_producao') or 'não informado (não cite)'}"]
    fr = m.get("frete_e_envio") or {}
    if isinstance(fr, dict):
        linhas.append("ENTREGA: " + " ".join(v for k, v in fr.items() if not k.startswith("_")))
    if m.get("aulas_e_workshops") is False:
        linhas.append("AULAS: a marca NÃO dá aulas nem workshops. Nunca ofereça.")
    try:
        idade = (agora().date() - date.fromisoformat(e.get("atualizado_em") or "")).days
    except ValueError:
        idade = None
    hoje = agora().date().isoformat()
    if idade is None or idade > VALIDADE:
        linhas.append("DATAS: a agenda de lançamentos e feiras está desatualizada: não fale de lançamento nem de feira.")
    else:
        col = [c for c in e.get("colecoes_em_destaque", []) if (c.get("ate") or "9") >= hoje >= (c.get("de") or "0")]
        for c in col:
            linhas.append(f"COLEÇÃO EM DESTAQUE AGORA: {c['nome']} (até {c['ate'][8:10]}/{c['ate'][5:7]}): {c.get('o_que_e', '')} "
                          f"{c.get('observacao', '')}")
        for x in e.get("lancamentos", []):
            if (x.get("data") or "9") >= hoje:
                linhas.append(f"LANÇAMENTO: {x.get('produto')} em {x.get('data')}: {x.get('o_que_e', '')}")
        for x in e.get("feiras_e_datas", []):
            if (x.get("fim") or x.get("inicio") or "") >= hoje:
                linhas.append(f"FEIRA: {x.get('nome')} de {x.get('inicio')} a {x.get('fim')}, {x.get('onde', '')}")
        if e.get("observacao"):
            linhas.append(f"Observação do dono: {e['observacao']}")
    linhas += _precos()
    linhas.append("Como usar: só ofereça o que está aqui; feche sempre com o canal de encomenda (WhatsApp ou direct). "
                  "Produto sem preço no catálogo (ex.: rolos Polvo e Renda nordestina, carimbo com logo): 'chama no "
                  "WhatsApp'. Nunca invente desconto, total, frete ou prazo diferente.")
    _cache = "\n".join(linhas)
    return _cache


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(texto())
