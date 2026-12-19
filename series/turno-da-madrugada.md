# Turno da Madrugada

Histórias de terror em plantões noturnos, em 2D flat no canvas, com
legendas palavra a palavra, um HUD de 3 caixas no topo e um **final A/B**:
o público escolhe nos comentários o que o personagem faz, e o episódio
seguinte segue a opção mais votada.

Exemplo: "Plantão do Quarto 9", EP1. A enfermeira Camila recebe uma
regra: se a campainha do quarto 9 tocar, nunca entrar. A pista vem de Seu
Antônio. A revelação é a placa do incêndio de 2004, que traz o nome da
Enf. Neide.

Vozes (eleven_v3, stability 0, tags de emoção):
- narrador: Will `h96v1HCJtcisNNeagp0R`
- jovem mulher: Thaís `t5q52frgoPLFcGZPyr7A`
- mulher mais velha: Ester `tafm7ExcoJRarAhYvRDv` (para fala de rádio, use
  `filtro_extra: "highpass=f=300,lowpass=f=3400"`)
- homem idoso: Neto `H6CTgG0uZDmiNsMwijeo`

Histórias já feitas: "O Último Espelho" (4 eps), "Plantão do Quarto 9" EP1,
"A Última Linha" EP1, "Ligação no Ar" EP1, "A Sirene" EP1 (2026-12-19,
no repositório: `episodios/turno-da-madrugada/a-sirene-ep01`).

**A Sirene:** vigia Lucas (fábrica Tecelagem Aurora, fechada desde 1986).
Regra da supervisora Dona Marta pelo rádio: quando a sirene das 3h tocar,
apaga tudo e não acende nada até ela parar, nem se for ela pedindo. Pista:
caderno do vigia antigo, "03:10, a Marta mandou acender". Revelação: a voz
da Marta pede para acender com a sirene ainda tocando, e o rádio estava sem
bateria; vulto na janela da fábrica. Final A/B: A responde pelo rádio, B
fica calado no escuro. EP2 segue a opção mais votada.

Sem créditos da ElevenLabs (até 03/01/2027), vozes offline Kokoro:
narrador pm_santa 0.98, Lucas pm_alex, Marta pf_dora com filtro de rádio,
"coisa" pf_dora grave (asetrate) com eco. Trilha e sirene sintetizadas em
numpy (audio/musica.wav, sirene.wav).
