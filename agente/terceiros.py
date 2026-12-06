# -*- coding: utf-8 -*-
"""Conteúdo de outros perfis (peças de clientes feitas com nossas ferramentas, antes e depois da queima,
vídeos de ateliês) — SÓ com autorização registrada.

Como funciona:
1. Peça autorização ao ateliê/cliente (modelo em pesquisa/pedido-de-autorizacao.md) e guarde o print da resposta.
2. Coloque o arquivo em midia/terceiros/ (ex.: cliente-prato-renda-queimado.jpg).
3. Registre em dados/terceiros.json: arquivo, autor (@), descricao, autorizado_em (AAAA-MM-DD), como.
4. A agência passa a usar; o crédito "Vídeo: @autor" entra na tela e "🎥 @autor" na legenda, sozinho.

Sem registro com data de autorização, o arquivo é ignorado. Concorrentes (outras marcas de ferramentas) nunca entram.
"""
from .config import DADOS, MIDIA, ler_json

PASTA = MIDIA / "terceiros"
REGISTRO = DADOS / "terceiros.json"
CRIADORES = DADOS / "criadores.json"


def _concorrentes():
    lista = ler_json(CRIADORES, {}) or {}
    return {c["perfil"].lower().lstrip("@") for c in lista.get("criadores", []) if c.get("concorrente")}


def autorizados():
    """{arquivo: {autor, descricao, ...}} só do que tem autorização, existe na pasta e não é concorrente."""
    reg = ler_json(REGISTRO, {}) or {}
    bloqueados = _concorrentes()
    out = {}
    for item in reg.get("midias", []):
        autor = (item.get("autor") or "").strip().lstrip("@")
        if not (autor and item.get("autorizado_em") and (PASTA / item.get("arquivo", "")).is_file()):
            continue
        if autor.lower() in bloqueados or item.get("concorrente"):
            continue
        out[item["arquivo"]] = {**item, "autor": "@" + autor}
    return out


def credito(nome):
    """'@autor' se a mídia é de terceiro autorizado, senão ''."""
    return autorizados().get(nome, {}).get("autor", "")


def creditos_da_legenda(nomes):
    autores = []
    for n in nomes:
        a = credito(n)
        if a and a not in autores:
            autores.append(a)
    return ("🎥 Imagens: " + ", ".join(autores) + " (com autorização)") if autores else ""
