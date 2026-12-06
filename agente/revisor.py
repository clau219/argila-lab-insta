# -*- coding: utf-8 -*-
"""Agente REVISOR: confere fatos, regras e tom do plano antes de qualquer coisa ir ao ar."""
import json

from .config import MODELO
from .ia import contexto_marca, perguntar

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["problemas"],
    "properties": {
        "problemas": {
            "type": "array",
            "description": "Cada problema: onde está (gancho, cena N, legenda, story), o que está errado e como corrigir",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["grave", "texto"],
                "properties": {
                    "grave": {"type": "boolean", "description": "true só se quebra uma regra marcada como grave acima"},
                    "texto": {"type": "string"},
                },
            },
        },
    },
}

SISTEMA = """Você é o REVISOR da agência que cuida do Instagram da argila lab (ferramentas para cerâmica). \
Nada é publicado sem a sua aprovação. Você recebe o plano do redator e confere, item por item:

1. FATOS: toda afirmação sobre produtos (medidas, material, como funciona), cuidados e técnicas de cerâmica \
precisa estar nos DADOS DA MARCA ou no GUIA DE CERÂMICA. Se não estiver, é problema grave.
2. REGRAS DA ESTRATÉGIA: nada de preço, prazo, desconto, frete, pronta-entrega, depoimento de cliente ou \
lançamento inventados. Preço: confira no CATÁLOGO DE PREÇOS (seção ESTOQUE E AGENDA): valor EXATO do mesmo \
produto; "Sob consulta" não tem valor; produto fora do catálogo não tem preço. Prazo (48 horas, sob encomenda) e \
entrega (rota semanal para Natal (RN), urgência a combinar) só como nos DADOS. É grave: oferecer aula ou \
workshop, peça pronta ou pronta-entrega (a marca não tem nada disso); pôr um preço sobre uma imagem que mostra \
outro produto; "Natal" sem deixar claro se é a data ou a cidade (a cidade é sempre "Natal (RN)"). Nada de \
prometer resposta automática por direct; WhatsApp correto (o de DADOS DA MARCA > contato); "link na bio" só se \
houver link preenchido lá.
3. COERÊNCIA ENTRE TEXTO E IMAGEM: o texto de cada cena tem que combinar com a mídia (pela descrição do \
catálogo e pela linha do nome do arquivo). Ex.: "carimbo" sobre a imagem do rolo é problema. As imagens são \
renders 3D ou imagens ilustrativas do catálogo: é grave chamar de "foto", "peça queimada" ou "resultado real".
4. FORMA: gancho até 8 palavras, textos de cena até 7, story até 12 (em mídia "cartao", um cartão só de texto: 6 a 18 palavras); no máximo UMA ênfase com \
*asteriscos* por texto; sem emojis nos textos de tela; sem CAIXA ALTA; português correto.
5. MÍDIA DE ATELIÊ/CLIENTE PARCEIRO (itens do catálogo com "credito"): o texto não pode dar a entender que a \
peça é nossa; não escreva o crédito (entra sozinho).
6. CLAREZA (grave): leia cada texto de tela como alguém que NÃO conhece a marca nem o termo técnico e vê a peça \
por 3 segundos, sem legenda. É grave: nome próprio (pessoa, ateliê, coleção, lugar) sem dizer o que é; termo \
técnico sem explicação quando ele é o assunto; nome de cliente sem autorização registrada; texto que não se \
entende sozinho; cartão só de texto citando um lugar ou evento sem contexto.
7. TOM: técnico e quente, direto, número concreto no lugar de adjetivo; sem "imperdível", "venha conferir", \
"garanta já", "perfeito"; "argila lab" sempre em minúsculas.

Marque cada problema com grave=true ou false. Só reprova o que for grave: fato não conferido, regra quebrada, \
texto que não se entende, imagem que não combina. Ajuste de gosto, de palavra ou de "baixa gravidade" é \
grave=false: não reprova, vira observação. Plano sem nada grave sai. Seja específico em cada problema para o redator conseguir corrigir sem adivinhar.

{contexto}
"""


def revisar(plano, catalogo):
    usados = {c["midia"] for c in plano["post"]["cenas"]} | {plano["story"]["midia"]}
    if plano["post"]["formato"] == "nenhum":  # story avulso
        plano = {"pilar": plano["pilar"], "story": plano["story"],
                 "post": "(não há post: revise só este story avulso do dia)"}
    cat = [c for c in catalogo if c["arquivo"] in usados]
    pedido = f"""=== CATÁLOGO (só as mídias usadas no plano) ===
{json.dumps(cat, ensure_ascii=False)}

=== PLANO DO REDATOR ===
{json.dumps({k: plano[k] for k in ("pilar", "post", "story")}, ensure_ascii=False)}

Revise."""
    r = perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="medium", modelo=MODELO, quem="revisor")  # trava de veto: Opus (pouco texto novo, barato)
    graves = [p["texto"] for p in r["problemas"] if p["grave"]]
    leves = [p["texto"] for p in r["problemas"] if not p["grave"]]
    # aprovado = nenhum problema grave; se reprovar, o redator recebe só os graves (os leves vão de observação)
    return {"aprovado": not graves, "problemas": graves or leves}
