# -*- coding: utf-8 -*-
"""Reunião semanal da agência: o analista fecha a semana e o estrategista monta a próxima.

    python -m agente.semanal        # grava relatorios/, dados/aprendizados.md, dados/pauta-semana.json
                                    # e relatorios/ultimo-aviso.md (texto do aviso enviado ao dono da marca)
"""
from .analista import RELATORIOS, analisar
import os

from .config import ler_json
from .estrategista import PAUTA, em_markdown, pauta_cobre_semana, planejar_semana


def main():
    relatorio = analisar()
    print(f"Analista: {relatorio}")
    if pauta_cobre_semana() and not os.environ.get("PAUTA_INICIO", "").strip():
        pauta = ler_json(PAUTA)
        print("Estrategista: a pauta salva já cobre os próximos 7 dias; mantida")
    else:
        pauta = planejar_semana()
        print("Estrategista: pauta da semana pronta")
    aviso = (relatorio.read_text(encoding="utf-8")
             + "\n\n---\n\n## Pauta dos próximos 7 dias\n\n" + em_markdown(pauta)
             + "\n\n_Quer mudar algo? Edite `dados/pauta-semana.json` ou use o campo \"pedido\" ao rodar "
               "o Instagram diário. Esta pauta entra no ar sozinha._\n")
    (RELATORIOS / "ultimo-aviso.md").write_text(aviso, encoding="utf-8")
    print(aviso)


if __name__ == "__main__":
    main()
