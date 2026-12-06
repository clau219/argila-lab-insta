# -*- coding: utf-8 -*-
"""Aprovação do dono da marca (dados/config.json → exigir_ok).

exigir_ok = false (automático): tudo sai no horário; se o dono responder "não" na Issue do dia, nada mais sai hoje.
exigir_ok = true: nada sai no horário sem o "ok" dele na programação do dia.

A programação das 07h15 (Issue com prévias, que chega por e-mail) é montada e revisada pela equipe.
O dono responde à Issue (no GitHub ou respondendo ao e-mail) com:
    ok            aprova tudo de hoje (stories e post)
    ok post       aprova só o post das 18h (com o story dele)
    ok stories    aprova só os stories avulsos
    não           cancela um ok anterior
Vale o último comentário do dono que for um desses. Sem ok, o horário passa e nada é publicado.

    python -m agente.aprovacao post      # imprime ok=true/false (e grava em $GITHUB_OUTPUT)
    python -m agente.aprovacao stories
"""
import os
import re
import sys
import unicodedata

import requests

from .config import DADOS, HISTORICO, agora, ler_json

API = "https://api.github.com"


def _norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", t).split()


def ler_decisao(texto):
    """'tudo' | 'post' | 'stories' | 'nao' | None (comentário que não é decisão)."""
    p = _norm(texto)
    if not p:
        return None
    if p[0] in ("nao", "cancela", "cancelar"):
        return "nao"
    if p[0] in ("ok", "aprovado", "aprovo", "pode"):
        resto = " ".join(p[1:4])
        if "post" in resto and "stor" not in resto:
            return "post"
        if "stor" in resto and "post" not in resto:
            return "stories"
        return "tudo"
    return None


def _get(caminho, **params):
    r = requests.get(f"{API}{caminho}", params=params, timeout=30, headers={
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
    r.raise_for_status()
    return r.json()


def decisao_de_hoje():
    repo, dono = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_REPOSITORY_OWNER"]
    hoje = agora().strftime("%d/%m/%Y")
    issues = _get(f"/repos/{repo}/issues", labels="programacao", state="all", per_page=10)
    issue = next((i for i in issues if hoje in i["title"]), None)
    if not issue:
        return None, "sem programação de hoje"
    decisao = None
    for c in _get(f"/repos/{repo}/issues/{issue['number']}/comments", per_page=100):
        if c["user"]["login"].lower() == dono.lower():
            d = ler_decisao(c["body"])
            decisao = d or decisao
    return decisao, f"Issue #{issue['number']}"


def plano_pronto(oque):
    """O que vai sair agora é exatamente o que estava na programação (e ainda não saiu)?"""
    if oque == "post":
        from .gerar import _plano_da_manha
        return bool(_plano_da_manha(ler_json(HISTORICO, [])))
    from .stories import _do_plano
    return bool(_do_plano(agora().hour))


def exigir_ok():
    return bool((ler_json(DADOS / "config.json") or {}).get("exigir_ok", True))


def post_ja_saiu_hoje():
    hoje = agora().date().isoformat()
    return any(h.get("tipo") == "post" and h.get("data", "")[:10] == hoje for h in ler_json(HISTORICO, []))


def aprovado(oque):
    if oque == "post" and post_ja_saiu_hoje():
        return False, "o post de hoje já saiu"
    if not exigir_ok():  # modo automático: sai sozinho, a não ser que o dono tenha respondido "não"
        try:
            decisao, onde = decisao_de_hoje()
        except Exception as e:  # sem acesso às Issues: segue o automático
            return True, f"automático (não deu para ler a Issue: {e})"
        barrado = decisao == "nao"
        return not barrado, f"automático; {onde}: {'o dono respondeu não' if barrado else 'sem veto'}"
    if not plano_pronto(oque):
        return False, f"não há {oque} montado na programação de hoje"
    decisao, onde = decisao_de_hoje()
    ok = decisao == "tudo" or decisao == oque
    return ok, f"{onde}: decisão do dono = {decisao or 'nenhuma ainda'}"


def main():
    oque = sys.argv[1] if len(sys.argv) > 1 else "post"
    ok, motivo = aprovado(oque)
    print(f"Aprovação ({oque}): {'OK' if ok else 'NÃO'} — {motivo}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"ok={'true' if ok else 'false'}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
