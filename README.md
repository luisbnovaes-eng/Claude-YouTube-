# Canal automático no YouTube

O Claude cria o episódio sozinho (roteiro, vozes, animação, legendas e mix),
coloca o vídeo em `fila/` e faz push. O GitHub Actions publica no YouTube e
move o vídeo para `publicados/`. Uma tarefa agendada no Claude Code dispara
isso no horário que você escolher.

```
tarefa agendada → Claude: roteiro → pipeline/build.py → confere → git push
                                                                   ↓
                                   GitHub Actions → API do YouTube → publicado
```

## Configuração (uma vez só, ~30 min)

### 1. GitHub
1. Crie um repositório **privado** vazio, por exemplo `canal-auto`.
2. Conecte o GitHub ao Claude em https://claude.ai/connect-github e instale o
   app do Claude nesse repositório.
3. Diga ao Claude o nome do repositório (`seu-usuario/canal-auto`). Ele
   envia estes arquivos e cria a tarefa agendada.

### 2. Google Cloud (permissão para postar no seu canal)
1. Acesse https://console.cloud.google.com e crie um projeto
   (ex. "canal-auto").
2. Em **APIs e serviços → Biblioteca**, ative a **YouTube Data API v3**.
3. Em **Tela de consentimento OAuth**: tipo *Externo*, preencha nome e e-mail
   e adicione o escopo `.../auth/youtube.upload`. Depois clique em
   **Publicar app** (status *Em produção*).
   > Em modo *Teste* a autorização expira a cada 7 dias e a automação para.
   > Em produção sem verificação aparece o aviso "app não verificado".
   > Clique em *Avançado → acessar* (o app é só seu).
4. Em **Credenciais → Criar credenciais → ID do cliente OAuth**, escolha o
   tipo *App para computador* e baixe o JSON.
5. No seu computador:
   ```
   pip install google-auth-oauthlib
   python3 pipeline/obter_token.py ~/Downloads/client_secret_XXX.json
   ```
   Entre com a conta **do canal** e autorize.
6. No GitHub, em **Settings → Secrets and variables → Actions → New
   repository secret**, crie `YT_CLIENT_ID`, `YT_CLIENT_SECRET` e
   `YT_REFRESH_TOKEN` com os valores impressos.
   **Não cole esses valores no chat.**

### 3. Auditoria do YouTube (para vídeos públicos)
Projetos novos da API que ainda não passaram pela auditoria só conseguem
enviar vídeos **privados**, e o YouTube não deixa torná-los públicos depois.
Para liberar:
- Preencha o formulário de auditoria em
  https://support.google.com/youtube/contact/yt_api_form, explicando que é
  um app próprio para publicar vídeos no seu canal. A análise costuma levar
  de dias a algumas semanas.
- Enquanto não aprovam, use `"privacidade": "private"`, confira os vídeos
  no YouTube Studio e reenvie pelo próprio Studio os que forem ao ar.

### Limites
- A cota padrão é de 10.000 unidades por dia, e cada upload custa cerca de
  1.600, então dá uns 6 vídeos por dia.
- Thumbnail personalizada exige canal verificado (por telefone). Shorts
  usam um quadro do vídeo.

## Uso manual
- "Crie o próximo episódio de *Qual monstro escapou?*" em qualquer sessão
  com este repositório.
- Para rodar a publicação sem esperar um push, use a aba **Actions →
  Publicar no YouTube → Run workflow**.

## Estrutura
| Pasta | O que tem |
|---|---|
| `CLAUDE.md` | regras que o Claude segue em toda sessão |
| `series/` | bíblia de cada série (estilo, vozes, episódios feitos) |
| `episodios/<serie>/epNN/` | `episodio.json` (roteiro + metadados), `anim.html` (animação), `audio/` |
| `pipeline/` | `tts.py` (vozes), `render.js` (vídeo), `mix.py` (áudio), `build.py` (tudo), `upload_youtube.py` |
| `fila/` | vídeos prontos esperando publicação |
| `publicados/` | metadados e link de cada vídeo publicado |
