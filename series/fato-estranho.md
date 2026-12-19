# Fato Estranho — canal de curiosidades (YouTube)

Slogan: "O mundo é mais estranho do que te contaram."
@ sugerido: `@fatoestranho`. Kit em `canal/marca/` (avatar, banner, marca d'água).

## Formato do vídeo (Shorts, 1080×1920, 40–60 s)
1. **Gancho (0–3 s):** o fato mais estranho logo na primeira frase, sem
   introdução ("Existe um animal que…").
2. **Quem/onde:** em uma frase.
3. **Número concreto:** algo que dê para mostrar na tela (contador, pilha).
4. **O mistério:** "Por muito tempo ninguém sabia…".
5. **A explicação:** simples, com um diagrama animado.
6. **A virada:** um detalhe a mais que surpreende.
7. **Encerramento:** "Segue o Fato Estranho pra descobrir mais uma amanhã."

## Pilares (um por dia da semana; pautas em `estrategia/pautas.md`)
Seg animais bizarros · Ter seu corpo é estranho · Qua espaço · Qui lugares
impossíveis · Sex **Mito ou Verdade?** (série fixa: pílula "MITO OU
VERDADE?", selo MITO rosa / VERDADE lima; estrutura em
`estrategia/conteudo.md`) · Sáb história estranha · Dom ciência do dia a dia
(ou pergunta dos comentários).

## Gancho, virada e o que nunca fazer
- O gancho já é o fato (modelos em `estrategia/conteudo.md`). Proibido
  abrir com "você sabia que", "olha isso", "fala, galera".
- A virada é um segundo fato menor que muda o jeito de ver o primeiro.
- Quando houver, puxe um gancho brasileiro (tem no Brasil? onde?).
- Nunca: "fato" sem 2 fontes, nojento/assustador demais, tragédia
  recente, política partidária, conselho médico, imagens ou personagens
  de terceiros, título que o vídeo não cumpre.

## Visual
- Fundo roxo (`MARCA.fundo`), destaques em lima `#d4ff3a`, branco, rosa
  `#ff4fa3` para alertas. Use `canal/marca/marca.js` no anim.html.
- Pílula no topo: "FATO #N". Olho-logo no gancho e no final.
- Desenhos simples e fofos em canvas (formas, sombras suaves) e números
  grandes animados. Nada de fotos ou imagens de terceiros.
- Legendas Oswald (automáticas). `destaques` = 3–6 palavras-chave; `OPCOES_LEGENDA.corDestaque = "#d4ff3a"`.
- Conteúdo para todos: nada nojento demais ou assustador.

## Voz
- Narrador: Rafael Valente `dX7gRq1dIvLTgUaWpEFn` (eleven_v3, stability 0),
  tom curioso e animado: `[animado]`, `[intrigado]`, `[rindo]`,
  `[surpreso]`.
- Música: leve e curiosa (pizzicato/marimba), volume baixo (-20 dB).

## Checagem de fatos (obrigatória)
- Cada afirmação precisa de **2 fontes confiáveis** (artigo científico,
  universidade, museu, agência ou imprensa séria), anotadas em
  `episodio.json` → `fontes`.
- Coloque as fontes também na descrição do YouTube.
- Hipótese é hipótese: "os cientistas acham que…".
- Nada de "fatos" virais sem origem (ex.: "usamos 10% do cérebro").
  Na dúvida, troque de tema.

## Ideias de pauta (não repetir o que estiver em publicados/)
cocô cúbico do vombate · polvo com 3 corações e sangue azul · mel que não
estraga · tardígrados no espaço · árvore que "anda" · chuva de peixes ·
lago rosa da Austrália · formiga-zumbi e o fungo · banana é radioativa (um
pouco) · Vênus tem dia mais longo que o ano · axolote que regenera ·
tubarão-da-groenlândia com séculos de vida
