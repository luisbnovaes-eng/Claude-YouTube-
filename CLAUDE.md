# Canal automático — regras para o Claude

Este repositório produz os vídeos do canal **Fato Estranho** (curiosidades,
YouTube Shorts, português do Brasil) e publica no YouTube sozinho. Toda
sessão (inclusive as agendadas) segue isto. A série principal é
`series/fato-estranho.md`; as outras bíblias em `series/` são de séries de
terror antigas, use só se pedirem.

## Rotina de um episódio novo
1. Leia `series/<serie>.md` (bíblia da série) e `publicados/` para saber o
   último episódio e não repetir história. No Fato Estranho, leia também
   `estrategia/pautas.md`, `estrategia/conteudo.md` e `estrategia/alcance.md`.
2. Escolha a pauta (Fato Estranho: data comemorativa do dia, se houver;
   senão a primeira pauta livre do pilar do dia da semana, fuso de
   Brasília, em `estrategia/pautas.md`; marque `[x]` com o episódio) e
   **cheque os fatos na web** (2 fontes confiáveis por
   afirmação, anotadas em `fontes` no episodio.json). Sem fontes, sem vídeo.
3. Escreva o roteiro em `episodios/<serie>/epNN/episodio.json` (formato em
   `episodios/teste/ep00/episodio.json`):
   - siga a estrutura da bíblia da série (curiosidades: gancho → número →
     mistério → explicação → virada → encerramento; terror: regra, pista e
     revelação que paga a regra).
   - falas com tags de emoção do eleven_v3: `[animado]`, `[intrigado]`,
     `[surpreso]`, `[rindo]`, `[sussurrando]`…
   - Shorts: 45–75 s, gancho nos 2 primeiros segundos.
4. Escreva `anim.html` (funções `cena(ctx,t,TL,W,H)` e `capa(ctx,W,H)`;
   contrato em `pipeline/render.js`). Sincronize sustos, bocas e cortes com
   os tempos de `TL.falas[].palavras`. Estilo visual conforme a bíblia.
5. Música/efeitos: gere com a API da ElevenLabs (sound-generation; Music API
   com composition_plan, seções ≥ 3000 ms) e salve em `audio/`.
6. `python3 pipeline/build.py episodios/<serie>/epNN`
7. **Confira antes de publicar** (obrigatório):
   - extraia 4–6 quadros com ffmpeg e olhe cada um (legenda legível, nada
     cortado, nada quebrado);
   - todas as falas com `nota_stt` ≥ 0.85 no `timeline.json` (senão
     reescreva a fala e rode de novo);
   - voz claramente acima da música (o mix já faz ducking; não suba SFX).
   Se algo falhar e você não conseguir corrigir, NÃO coloque na fila:
   deixe em `episodios/` e explique no resumo.
8. Preencha `youtube` no episodio.json (título ≤ 100 caracteres com gancho,
   descrição, tags, `conteudo_sintetico: true`). Fato Estranho: título por
   uma das fórmulas de `estrategia/conteudo.md`; descrição no molde de lá
   (abre com pergunta para comentar, fontes, chamada para compartilhar);
   tags base + pilar + específicas de `estrategia/alcance.md`. Para agendar, use
   `publicar_em` no fuso de Brasília (`-03:00`).
9. `git add -A && git commit -m "EP NN <serie>: <título>" && git push`
   O GitHub Actions publica o que está em `fila/`.
10. Termine com um resumo curto: série, título, duração, link do commit.

## Até 03/01/2027: modo sem créditos da ElevenLabs
Os créditos da ElevenLabs acabaram e renovam em 03/01/2027. Até lá:
- `build.py` detecta sozinho e usa a **voz offline** (`pipeline/tts_offline.py`,
  Kokoro `pm_santa`). Não tente gerar voz, música ou efeitos na ElevenLabs.
- Música: use `"musica": {"arquivo": "musica.mp3", "vol": -20}`; se o arquivo
  não existir, o build copia `canal/musica/padrao.mp3`. Sem `sfx`.
- Escreva números por extenso nas falas ("vinte e oito graus") e frases
  curtas, separadas por vírgula/ponto (a sincronia das legendas é por frase).
- `nota_stt` fica `null` (não há transcrição): no passo 7, troque essa
  checagem por conferir que nenhuma fala passa de ~6 s e que as legendas
  aparecem nos quadros extraídos. As outras checagens continuam.
- A partir de 03/01/2027 tudo volta ao normal sozinho (o build vê os créditos).

## Regras fixas
- Vozes: `eleven_v3`, stability 0, 2 takes por fala (o pipeline escolhe o
  take que a transcrição lê melhor). Vozes por personagem ficam na bíblia.
- Legendas sempre a partir dos tempos reais (scribe_v1), nunca estimados.
- Voz ~15 dB ou mais acima do fundo. Efeitos discretos.
- Personagens e mundos **originais**: não copie personagens, nomes ou visual
  de filmes, jogos ou animes existentes.
- Conteúdo marcado como feito com IA (`conteudo_sintetico: true`).
- Nunca coloque chaves ou tokens em arquivos do repositório.
- Arquivos em `fila/` devem ter menos de 95 MB.
