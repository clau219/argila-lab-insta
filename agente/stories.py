# -*- coding: utf-8 -*-
"""Stories avulsos ao longo do dia (manhã, almoço, tarde), além do story que sai com o post das 18h.
Tipos de story da argila lab: TIPOS abaixo.

    python -m agente.stories gerar            # redator de stories → revisor → arte, em saida/
    python -m agente.stories gerar --exemplo  # sem IA (teste de renderização)
    MIDIA_URL=https://... python -m agente.stories publicar
"""
import json
import os
import shutil
import sys

from .config import DADOS, HISTORICO, RAIZ, SAIDA, agora, gravar_json, ler_json

HORARIOS = ["09:00", "12:30", "15:30"]
PLANO_DIA = DADOS / "stories-hoje.json"
PREVIAS = RAIZ / "relatorios" / "previas"

TIPOS = {
    "bom-dia-do-atelie": "Bom dia do ateliê: uma imagem bonita de ferramenta ou de textura na argila com uma frase "
                         "leve de manhã.",
    "processo-do-dia": "Um passo do processo (desenho, impressão 3D, teste na argila, embalagem), com imagem do "
                       "catálogo que mostre isso, explicado em uma frase.",
    "detalhe-da-ferramenta": "Um detalhe com número concreto dos DADOS (medida, encaixe, relevo), com a imagem "
                             "da ferramenta.",
    "do-catalogo": "Uma ferramenta do CATÁLOGO DE PREÇOS com o preço exato + 'feito sob encomenda em 48 h' + "
                   "WhatsApp. Só com imagem do catálogo de mídia que mostre ESSA ferramenta; sem imagem dela, use "
                   "cartão. Na época de uma COLEÇÃO EM DESTAQUE (ex.: Natal), prefira itens dela.",
    "entrega": "Como encomendar e receber: produção sob encomenda em 48 h, rota semanal para Natal (RN), urgência "
               "a combinar (só o que está em DADOS DA MARCA), em cartão.",
    "pergunta": "Uma pergunta para o seguidor responder por mensagem (qual textura você usaria num prato? carimba "
                "no couro ou mais mole?). Não há figurinha de enquete: peça para responder o story.",
    "dica-de-cuidado": "Uma dica de cuidado com a ferramenta ou de uso (DADOS > cuidados_com_a_ferramenta, GUIA DE "
                       "CERÂMICA), em cartão ou com a imagem da ferramenta.",
}

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["tipo", "porque", "midia", "rotulo", "texto"],
    "properties": {
        "tipo": {"type": "string", "enum": list(TIPOS)},
        "porque": {"type": "string", "description": "Uma frase: por que este story agora"},
        "midia": {"type": "string", "description": "Nome exato de um arquivo do catálogo ou \"cartao\""},
        "rotulo": {"type": "string", "description": "Assunto do cartão, 2 a 5 palavras, aparece acima do texto "
                                                    "(ex.: 'Cuidado com o PLA', 'Glossário do barro', 'Pergunta do dia', "
                                                    "'Lançamento'). Vazio quando a mídia é imagem."},
        "texto": {"type": "string", "description": "Texto na tela, sem emojis, no máximo UMA ênfase com *asteriscos*: "
                                                   "com foto até 12 palavras; em \"cartao\" de 6 a 18 palavras"},
    },
}

SISTEMA = """Você é o REDATOR DE STORIES da agência que cuida do Instagram da argila lab (@argila_lab), marca de \
ferramentas para cerâmica feitas em impressão 3D. O objetivo dos stories é deixar o perfil sempre presente para \
ceramistas ao longo do dia: leves, variados, úteis e bonitos. A marca NÃO dá aulas e NÃO tem estoque (tudo sob encomenda). Cada execução produz UM story. Tipos possíveis:
{tipos}

CONTEXTO É OBRIGATÓRIO: o story é visto por alguém que NÃO conhece a marca, em 3 segundos, sem legenda. Ele precisa entender sozinho o que é e por que importa. Por isso:
- Nunca cite um nome próprio (pessoa, ateliê, coleção, feira, lugar) sem dizer o que é. Nome de cliente só com autorização registrada.
- "Natal" é ambíguo: a data é "Natal"; a cidade é sempre "Natal (RN)" (ex.: "entregamos em Natal (RN) toda semana").
- Termo técnico que é o assunto do story vem explicado ("ponto de couro: a argila firme, ainda úmida").
- Cartão só de texto serve para dica, glossário, pergunta, contagem para lançamento. Nunca um cartão só de texto citando um lugar ou evento sem dizer o que é e onde.
- Em cartão, preencha "rotulo" com o assunto (ex.: "Cuidado com o PLA").

Regras: siga a estratégia (nunca invente fato, preço, prazo, vaga ou estoque; fatos só dos DADOS DA MARCA e do \
GUIA DE CERÂMICA; preço só do CATÁLOGO DE PREÇOS e exatamente como lá; prazo e entrega só dos DADOS). As imagens do catálogo são renders 3D: \
nunca diga "foto" nem "peça queimada". Não repita o tipo nem a mídia dos stories que já saíram hoje e evite \
repetir os de ontem. Imagens marcadas como baixa resolução não servem para story. Escreva em português do \
Brasil, tom técnico e quente, direto; "argila lab" sempre em minúsculas.

{contexto}
"""

EXEMPLO = {"tipo": "dica-de-cuidado", "porque": "exemplo", "midia": "cartao", "rotulo": "Cuidado com o PLA",
           "texto": "Seque sua ferramenta à sombra: o PLA deforma acima de *55 °C*."}
EXEMPLO_FOTO = {"tipo": "detalhe-da-ferramenta", "porque": "exemplo", "midia": "carimbo-marca-argila-lab.jpg",
                "rotulo": "", "texto": "Topo arredondado de *0,2 mm*: marca sem arrancar a argila"}


def _turno(h):
    return "manhã" if h < 11 else ("almoço" if h < 14 else "tarde")


def _stories_recentes(historico, dias=2):
    limite = agora().date().toordinal() - dias + 1
    out = []
    for h in historico:
        if h.get("tipo") != "story":
            continue
        try:
            from datetime import date
            d = date.fromisoformat(h["data"][:10])
        except (KeyError, ValueError):
            continue
        if d.toordinal() >= limite:
            out.append(f"- {h['data'][:16].replace('T', ' ')} | {h.get('pilar')} | mídia: {', '.join(h.get('midias', []))} "
                       f"| texto: \"{h.get('gancho')}\"")
    return "\n".join(out) or "(nenhum)"


def planejar_story(historico, extra="", correcoes=None, anterior=None, horario=None):
    from .estrategista import pauta_de_hoje
    from .ia import contexto_marca, perguntar
    from .planejar import catalogo_midia, catalogo_texto, com_usos
    catalogo = com_usos(catalogo_midia(), historico)
    hoje = agora()
    dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][hoje.weekday()]
    pauta = pauta_de_hoje()
    h, m = (int(x) for x in (horario or hoje.strftime("%H:%M")).split(":"))
    pedido = f"""Hoje: {dia}, {hoje.strftime('%d/%m/%Y')}. Este story vai ao ar às {h:02d}h{m:02d} (Brasília) — story da {_turno(h)}.

=== STORIES DE ONTEM E DE HOJE ===
{_stories_recentes(historico)}

=== POST DE FEED DE HOJE (sai às 18h; o story pode conversar com ele, sem repetir) ===
{json.dumps(pauta, ensure_ascii=False) if pauta else "(sem pauta)"}
{extra}
Planeje o story."""
    if correcoes:
        pedido += f"""

=== SUA VERSÃO ANTERIOR ===
{json.dumps(anterior, ensure_ascii=False)}

=== CORREÇÕES DO REVISOR (atenda TODAS) ===
{correcoes}"""
    sistema = SISTEMA.format(tipos="\n".join(f"- {k}: {v}" for k, v in TIPOS.items()), contexto=contexto_marca())
    st = perguntar(sistema, pedido, ESQUEMA, esforco="medium", quem="redator de stories",
                   fixo=catalogo_texto(catalogo))
    existentes = {c["arquivo"] for c in catalogo}
    if st["midia"] not in existentes:
        st["midia"] = "cartao"
    return st, catalogo


def agencia_story(historico, extra="", rodadas=3, horario=None):
    from .revisor import revisar
    st, catalogo = planejar_story(historico, extra, horario=horario)
    ata = [f"Redator de stories: {st['tipo']} · \"{st['texto']}\""]
    for rodada in range(1, rodadas + 1):
        plano = {"pilar": f"story: {st['tipo']}", "post": {"formato": "nenhum", "cenas": []},
                 "story": {"midia": st["midia"], "texto": st["texto"]}}
        rev = revisar(plano, catalogo)
        if rev["aprovado"]:
            ata.append(f"Revisor (rodada {rodada}): aprovou" + (" — obs.: " + " | ".join(rev["problemas"]) if rev["problemas"] else ""))
            return st, ata
        ata.append(f"Revisor (rodada {rodada}): REPROVOU — " + " | ".join(rev["problemas"]))
        if rodada == rodadas:
            raise RuntimeError("O revisor barrou o story: " + " | ".join(rev["problemas"]))
        st, _ = planejar_story(historico, extra, "\n".join(f"- {p}" for p in rev["problemas"]), st, horario)
        ata.append(f"Redator reescreveu: \"{st['texto']}\"")


def _slot(hora):
    return HORARIOS[0] if hora < 11 else (HORARIOS[1] if hora < 14 else HORARIOS[2])


def planejar_dia(historico=None):
    """De manhã: a equipe planeja e revisa os 3 stories do dia e gera as prévias (dados/stories-hoje.json)."""
    from PIL import Image
    from .renderizar import rodar, story
    historico = ler_json(HISTORICO, []) if historico is None else historico
    hoje = agora().date().isoformat()
    pasta = PREVIAS / hoje
    pasta.mkdir(parents=True, exist_ok=True)
    anterior = ler_json(PLANO_DIA) or {}
    feitos = {x["horario"]: x for x in anterior.get("stories", []) if x.get("texto")} if anterior.get("data") == hoje else {}
    dia = {"data": hoje, "stories": []}
    for hr in HORARIOS:
        if hr in feitos:  # já planejado hoje: mantém (e a prévia)
            dia["stories"].append(feitos[hr])
            continue
        if hr < agora().strftime("%H:%M"):  # execução tardia: horário já passou
            dia["stories"].append({"horario": hr, "tipo": "-", "midia": "", "texto": "", "passou": True})
            continue
        ja = "".join(f"\n- {x['horario']}: {x['tipo']} · {x['midia']} · \"{x['texto']}\"" for x in dia["stories"] if x.get("texto"))
        extra = f"=== OUTROS STORIES JÁ PLANEJADOS PARA HOJE (não repita tipo nem mídia) ==={ja}\n" if ja else ""
        try:
            st, ata = agencia_story(historico, extra, horario=hr)
        except Exception as e:  # um story barrado não derruba os outros
            dia["stories"].append({"horario": hr, "tipo": "-", "midia": "", "texto": "", "erro": str(e)[:300]})
            continue
        nome = "story-" + hr.replace(":", "")
        peca = story(st["midia"], st["texto"], pasta, nome, st.get("rotulo", ""))
        previa = pasta / f"{nome}.jpg"
        if peca["video"]:
            rodar(["-ss", "2", "-i", pasta / peca["arquivo"], "-frames:v", "1", "-q:v", "4", previa])
            (pasta / peca["arquivo"]).unlink()
        im = Image.open(previa)
        im.thumbnail((540, 960))
        im.convert("RGB").save(previa, quality=82)
        dia["stories"].append({**st, "horario": hr, "ata": ata, "previa": previa.relative_to(RAIZ).as_posix()})
    gravar_json(PLANO_DIA, dia)
    return dia


def _do_plano(hora):
    """Story planejado de manhã para este horário (se ainda não saiu)."""
    dia = ler_json(PLANO_DIA) or {}
    if dia.get("data") != agora().date().isoformat():
        return None
    hr = _slot(hora)
    if any(h.get("slot") == f"{dia['data']} {hr}" for h in ler_json(HISTORICO, [])):
        return None  # este horário já saiu (ex.: execução manual): planeja na hora
    st = next((x for x in dia["stories"] if x.get("horario") == hr and x.get("texto") and not x.get("erro")), None)
    return ({k: v for k, v in st.items() if k != "previa"}, hr) if st else None


def gerar(exemplo=False, pedido=""):
    from .renderizar import story
    historico = ler_json(HISTORICO, [])
    planejado = None if (exemplo or pedido) else _do_plano(agora().hour)
    if exemplo:
        st, ata = dict(EXEMPLO), ["Story de exemplo (sem IA)."]
    elif planejado:
        st, hr = planejado
        ata = st.pop("ata", []) + [f"Story planejado de manhã para as {hr} (está na programação do dia)."]
        st["slot"] = f"{agora().date().isoformat()} {hr}"
    else:
        extra = f"Instrução extra do dono da marca: {pedido}\n" if pedido else ""
        st, ata = agencia_story(historico, extra)
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    SAIDA.mkdir(parents=True)
    nome = "story-" + agora().strftime("%Y%m%d-%H%M")
    st["peca"] = story(st["midia"], st["texto"], SAIDA, nome, st.get("rotulo", ""))
    st["ata"] = ata
    st["gerado_em"] = agora().isoformat()
    gravar_json(SAIDA / "story.json", st)
    (SAIDA / "index.html").write_text("<!doctype html><title>midia</title>", encoding="utf-8")
    (SAIDA / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Story: {st['tipo']} · {st['midia']} · \"{st['texto']}\"")


def publicar():
    from .instagram import Instagram
    from .publicar import esperar_no_ar
    base = os.environ["MIDIA_URL"].rstrip("/")
    st = ler_json(SAIDA / "story.json")
    if not st:
        sys.exit("saida/story.json não encontrado — rode 'gerar' antes.")
    url = f"{base}/{st['peca']['arquivo']}"
    esperar_no_ar(url)
    r = Instagram().story(url, video=st["peca"]["video"])
    historico = ler_json(HISTORICO, [])
    historico.append({"data": agora().isoformat(), "tipo": "story", "formato": "story",
                      "pilar": f"story: {st['tipo']}", "gancho": st["texto"],
                      "midias": [st["midia"]], "media_id": r["media_id"],
                      "slot": st.get("slot") or f"{agora().date().isoformat()} {_slot(agora().hour)}"})
    gravar_json(HISTORICO, historico)
    print("Story publicado")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    acao = sys.argv[1] if len(sys.argv) > 1 else "gerar"
    if acao == "publicar":
        publicar()
    elif acao == "planejar-dia":
        planejar_dia()
    else:
        if "--exemplo-foto" in sys.argv:
            EXEMPLO.clear()
            EXEMPLO.update(EXEMPLO_FOTO)
        gerar("--exemplo" in sys.argv or "--exemplo-foto" in sys.argv, os.environ.get("PEDIDO_EXTRA", ""))
