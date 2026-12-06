# Agência do Instagram: @argila_lab

Mesma agência que roda no Instagram das casas de temporada (guia completo em `AGENCIA-COMO-FUNCIONA.md`),
adaptada à **argila lab, de ferramentas para cerâmica**. **Antes de ligar, veja `PENDENCIAS.md`.**

## A equipe (agentes)

| Agente | Arquivo | Quando | O que faz |
|---|---|---|---|
| Analista | `agente/analista.py` | segunda 9h | Lê as métricas, escreve o relatório da semana (`relatorios/`) e os aprendizados (`dados/aprendizados.md`) |
| Estrategista | `agente/estrategista.py` | segunda 9h | Monta a pauta dos próximos 7 dias (`dados/pauta-semana.json`), por pilar e linha de produto |
| Redator | `agente/planejar.py` | todo dia | Escreve o post do dia: gancho, cenas, legenda, hashtags, story |
| Revisor | `agente/revisor.py` | todo dia | Confere fatos, preços, prazos e regras; na 4ª reprovação **nada é publicado** |
| Diretor de arte | `agente/diretor_arte.py` | todo dia | Olha as peças prontas e pede ajustes se algo ficou feio |
| Publicador | `agente/publicar.py` | 18h | Posta no Instagram e registra no histórico |
| Redator de stories | `agente/stories.py` | de manhã (9h, 12h30, 15h30) | Bom dia do ateliê, processo, detalhe da ferramenta, do catálogo (preço), entrega, pergunta, dica de cuidado |

Horários (Brasília): **07h15** sai a programação do dia por e-mail (Issue), com as prévias dos 3 stories e do
post. **9h, 12h30 e 15h30** saem os stories, **18h** o post com o story dele e **segunda às 9h** o relatório e a
pauta da semana.

**Nada sai sem o seu ok.** A programação das 07h15 já vem montada, revisada pelo revisor e pelo diretor de arte,
com as prévias. Responda à Issue (no GitHub ou respondendo ao e-mail) com **ok** (tudo), **ok post**, **ok stories**
ou **não** (cancela). Nos horários, a agência confere a sua resposta (`agente/aprovacao.py`) e só publica o que
estava na programação e foi aprovado; sem ok, o horário passa sem publicar. Rodar à mão (Run workflow → publicar)
continua valendo como ordem sua.

## O que muda em relação à agência original

| Original (casas) | argila lab |
|---|---|
| Fotos das casas | `midia/fotos/`: 16 renders 3D + 121 imagens ilustrativas dos catálogos (produto e preço na descrição) |
| `dados/casas.json` | `dados/marca.json`: linhas de produto, medidas, cuidados, contato, CTA (null = pendente) |
| `dados/pipa.json` | `dados/guia_ceramica.json`: glossário, técnicas, PLA. Só entram os itens que você marcou como conferidos (`false`) |
| `agente/calendario.py` (iCal do Stays + preços) | `agente/estoque.py`: sob encomenda (48 h), entrega, **catálogo de preços** (`dados/catalogo_precos.json`, 150 itens dos PDFs) e datas (`dados/estoque.json`: coleções, lançamentos, feiras) |
| Selo da casa (terracota-/frida-/azul-) | Selo da **linha** pelo prefixo do arquivo: `rolo-`, `carimbo-`, `cortador-`, `molde-`, `extrusora-`, `embalagem-` |
| Identidade "Casas em Pipa" (cobogó, Fraunces) | `agente/marca.py`: creme/grafite/terracota, Zilla Slab + IBM Plex Mono, vaso em corte, sulcos do torno, linha de cota |
| Cartela "Reserve pelo WhatsApp" | "Encomendas pelo WhatsApp" + (84) 99201-8148 + @argila_lab |
| Tipos de story de Pipa | Tipos do ateliê (`stories.py → TIPOS`) |
| Criadores de Pipa | Ateliês/clientes que autorizam fotos das peças feitas com nossas ferramentas (`dados/terceiros.json`) |

## Configuração (uma vez)

### 1. Token do Instagram (Meta): cerca de 15 min
A conta @argila_lab precisa ser **profissional** e estar **ligada a uma Página do Facebook**.

1. Entre em <https://developers.facebook.com/apps> → **Criar app** → tipo **Empresa (Business)**.
2. No app, adicione o produto **Instagram** → "API setup with Facebook login".
3. Abra o **Graph API Explorer** (<https://developers.facebook.com/tools/explorer>), escolha o app, clique em
   **Generate Access Token** e marque: `instagram_basic`, `instagram_content_publish`,
   `instagram_manage_insights`, `pages_show_list`, `pages_read_engagement`, `business_management`.
4. Troque por um token de longa duração. No Explorer, rode
   `oauth/access_token?grant_type=fb_exchange_token&client_id=ID_DO_APP&client_secret=CHAVE_SECRETA&fb_exchange_token=TOKEN_GERADO`
5. Com o token longo, rode `me/accounts` e copie o `access_token` da Página (este **não expira**) e o `id` dela.
6. Rode `ID_DA_PAGINA?fields=instagram_business_account`. O número que aparece é o **IG_USER_ID**.
7. Em <https://developers.facebook.com/tools/debug/accesstoken>, confira que o token da Página diz "Expires: Never".

O app pode ficar em modo de desenvolvimento: como administrador, você publica na sua própria conta.

### 2. Chave da API do Claude
<https://console.anthropic.com> → API Keys → crie uma chave e **coloque crédito**. A estimativa é de uns
US$ 20–25 por mês.

### 3. Repositório no GitHub
1. Crie um repositório **público** vazio (ex.: `argila-lab-insta`) e envie esta pasta `INSTAGRAM/` para ele.
2. **Settings → Pages → Source: GitHub Actions**.
3. **Settings → Secrets and variables → Actions → New repository secret**: crie `ANTHROPIC_API_KEY`,
   `IG_USER_ID` e `IG_ACCESS_TOKEN`.
4. **Watch → Custom → Issues**, para receber os e-mails.

### 4. Primeiro teste
**Actions → Instagram diário → Run workflow** em modo **ensaio**: gera sem postar. O plano aparece no resumo
e os arquivos ficam em *Artifacts → conteudo-do-dia*. Quando gostar, rode em modo **publicar**.

## Uso no dia a dia
- **Preços** (`dados/catalogo_precos.json`): extraídos dos catálogos em PDF; atualize quando mudar.
- **Datas** (`dados/estoque.json`): coleções em destaque, lançamentos, feiras. Atualize `atualizado_em`.
  Para ver o que a equipe lê hoje: `python -m agente.estoque`.
- **Fatos da marca** (`dados/marca.json`): o que não está lá, a equipe não afirma.
- **Guia de cerâmica** (`dados/guia_ceramica.json`): confira e marque `false` no que pode ir aos posts.
- **Imagens novas**: `.jpg` em `midia/fotos/` com o prefixo da linha (ex.: `carimbo-ateliê-x.jpg`) e uma
  linha em `dados/catalogo_fotos.json` (arquivo, linha, descrição).
- **Vídeos**: `.mp4` em `midia/videos/` + `.txt` de mesmo nome com a descrição.
- **Fotos de clientes**: só com autorização (`pesquisa/pedido-de-autorizacao.md` → `midia/terceiros/` +
  `dados/terceiros.json`). O crédito entra sozinho.
- **Mudar tom, temas, regras**: `estrategia.md`.
- **Mudar cores, fontes e layout**: `agente/marca.py` e `agente/renderizar.py`. Depois regere o manual com
  `python -m agente.manual_marca`.
- **Pedir um post específico**: Run workflow → publicar → campo "pedido".
- **Corrigir antes de sair**: apague `dados/post-hoje.json` ou a entrada em `dados/stories-hoje.json`; a
  equipe refaz na hora.
- **Pausar**: Actions → workflow → "…" → **Disable workflow**.

## Limites da API do Instagram
Stories sem figurinhas (enquete, link, música), Reels sem música do Instagram e até 50 publicações por dia.

## Testar no computador
```
pip install -r requirements.txt
python -m agente.gerar --exemplo               # Reels de exemplo em saida/, sem IA
python -m agente.stories gerar --exemplo       # story (cartão) de exemplo, sem IA
python -m agente.stories gerar --exemplo-foto  # story com imagem, sem IA
python -m agente.estoque                       # o que a equipe lê do estoque hoje
python -m agente.manual_marca                  # regera marca/manual.png e marca/exemplos/
```
