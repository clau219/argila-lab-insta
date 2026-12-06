# Checklist para ligar a agência do @argila_lab

O código já está pronto e renderiza com a identidade da argila lab (teste local em `relatorios/teste-local/`).
Para ele postar sozinho, faltam os itens abaixo. **Todos são seus**: tokens, senhas e chaves você mesmo digita.
Criar app ou conta, aceitar termos e mudar configuração de conta também ficam com você.

## 0. Confirmado em 05/12/2026 ✔
Só ferramentas, sem aulas e sem estoque (tudo sob encomenda, 48 h). Encomendas pelo WhatsApp (84) 99201-8148.
Entrega: rota semanal para Natal (RN), urgência a combinar, e envio para todo o Brasil com rastreio. Pagamento:
Pix ou cartão. Preços: os três catálogos em PDF, extraídos para `dados/catalogo_precos.json` (150 itens). As 121
imagens dos catálogos entraram no acervo, uma por produto. A cartela e os stories fecham com o WhatsApp.

## 1. Dados da marca que ainda faltam (`dados/marca.json`)
- [ ] **Site/catálogo online** e se a **bio tem link** (`contato.site_ou_catalogo_online`, `contato.link_na_bio`).
  Sem isso, a agência nunca escreve "link na bio".
- [ ] Opcional: valor de frete, endereço de retirada. Dia da rota para Natal (RN): ainda não definido (a equipe não cita dia).
- [ ] **Preços dos produtos que têm imagem, mas não estão no catálogo**: rolos Polvo e Renda nordestina, rolo de mão,
  carimbo com logo do ateliê. Hoje a equipe diz "chama no WhatsApp".
- [ ] **Quando mudar preço ou sair catálogo novo**: atualize `dados/catalogo_precos.json` ou me peça para
  extrair do PDF novo. Os catálogos dizem "preços sujeitos a alteração".
- [ ] **Lançamentos e feiras** com data em `dados/estoque.json`. A Coleção de Natal 2026 (02 a 25/12) já está lá.
- [ ] **Conferir o guia de cerâmica** (`dados/guia_ceramica.json`). Os itens marcados com `true` foram
  escritos pela IA a partir de conhecimento geral (ponto de couro, barbotina, biscoito, como carimbar...).
  Corrija e troque para `false`. Só os itens `false` chegam à equipe.

## 2. Mídia
- [ ] **Confirme as 16 imagens de `midia/fotos/`.** São renders 3D dos seus produtos, copiados da pasta. Ficaram de
  fora os carimbos personalizados de clientes, o Kit Nordeste
  (ícones ainda em aprovação), a Flor do Sertão (traçada de uma referência externa) e o gabarito de ondas.
  Se algum desses puder ir ao ar, copie para `midia/fotos/` com o prefixo da linha e registre em
  `dados/catalogo_fotos.json`.
- [x] **Imagens dos catálogos**: as 121 entraram em `midia/fotos/` (prefixo da linha + nome do produto) e em
  `dados/catalogo_fotos.json`, com produto, preço e página de origem. A equipe as chama de "imagem ilustrativa",
  nunca de "foto". Ficaram sem imagem 29 itens do catálogo geral (o PDF dele não tem fotos).
- [ ] **Fotos reais e vídeos curtos** (vertical, até ~100 MB): rolo passando na argila, carimbo marcando,
  impressora imprimindo, embalagem sendo montada. Coloque em `midia/videos/` com um `.txt` de mesmo nome que
  descreve o vídeo. Em cerâmica, vídeo de processo é o que mais rende.
- [ ] **Antes e depois da queima**: só com clientes que autorizarem (você não tem forno). Use a mensagem
  pronta em `pesquisa/pedido-de-autorizacao.md` e registre em `dados/terceiros.json`.
- [ ] Opcional: **música livre de direitos** em `midia/musica/` (sem ela, o Reels sai sem som).

## 3. Instagram ✔ (06/12/2026)
- [x] @argila_lab profissional e ligado à Página do Facebook **Argila lab** (ID 1440234845849778).

## 4. Meta for Developers
- [x] App **Agente Argila Lab** (ID 4867460476820742), caso de uso "Gerenciar mensagens e conteúdo no
  Instagram", configuração com login do Facebook, 6 permissões ativadas.
- [x] Token de usuário gerado no Graph API Explorer com as 6 permissões.
- [x] **IG_USER_ID = 17841412767086418** (é este valor que vai no secret `IG_USER_ID`).
- [x] Token estendido e **token da Página** gerado (06/12/2026): tipo Page, **Expira: Nunca**, 6 escopos ok.
- [x] Token da Página copiado para o secret `IG_ACCESS_TOKEN` no GitHub (06/12/2026).
- [ ] **Até ~06/03/2027**: o "acesso aos dados" vence em 90 dias se ninguém renovar. Para renovar, abra o
  Graph API Explorer com o app Agente Argila Lab e clique em Generate Access Token (autorize de novo).
  Se a agência começar a falhar com erro de token, é isso.

## 5. Anthropic (Claude)
- [x] Chave de API **argila-lab-insta** criada (06/12/2026), sem expiração, e guardada só no secret
  `ANTHROPIC_API_KEY`. Se vazar, apague no console e crie outra.
- [ ] **Acompanhar o saldo** da conta (estimativa: uns US$ 20–25/mês). Sem saldo, a agência para.

## 6. GitHub — repositório https://github.com/clau219/argila-lab-insta
- [x] Repositório público criado e esta pasta enviada (06/12/2026).
- [x] **Settings → Pages → Source: GitHub Actions**.
- [x] **Watch → Custom → Issues**.
- [x] Os 4 workflows estão **desligados** (Disabled) até você liberar: nada roda nem publica sozinho.
- [x] Os 3 secrets criados (06/12/2026): `IG_USER_ID`, `IG_ACCESS_TOKEN`, `ANTHROPIC_API_KEY`.
- [x] Primeiro ensaio (06/12/2026, run #1): sucesso em 2 min. Carrossel "Do catálogo" com 6 rolos de Natal,
  aprovado pelo revisor e pelo diretor de arte (8/10); preços e medidas conferidos com o catálogo. Nada foi
  publicado. O workflow voltou a ficar desligado.
- [x] **Primeiro post publicado** (06/12/2026, 10h32, run #2): o carrossel do ensaio + o story Boneco de Neve,
  aprovados pelo dono. https://www.instagram.com/p/Dgm9_gTDvNp/
- [x] **Publicação automática** (06/12/2026): `dados/config.json` → `exigir_ok: false`. Tudo sai sozinho nos
  horários; responder **não** na Issue da programação barra o que ainda não saiu no dia. Para voltar a exigir
  o seu ok antes de cada publicação, troque para `true`.
- [x] **Os 4 workflows ligados** (06/12/2026). Pauta de 07 a 13/12 montada pela agência (`dados/pauta-semana.json`);
  a reunião de segunda 07/12 mantém essa pauta e a próxima é feita em 14/12.
- [x] Apresentação da semana para os sócios: https://claude.ai/artifact/LFTNWAiNLE6uRPSgwvchbp

**Atualizar o repositório depois de mexer na pasta**: `git add -A`, `git commit -m "..."`, `git push`.
