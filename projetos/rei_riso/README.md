# Rei Riso — curta original em bonecos de peças (20 s, 1080×1920, 30 fps)

Personagens, cenário e trilha originais, feitos do zero no Blender (bpy 5.3, Cycles CPU).

- **Rei Riso:** vilão com máscara de porcelana rachada e sorriso costurado que rasga e vira gargalhada. Usa capuz carmesim, coroa de ferro torta, correntes, foice e capa esfarrapada com simulação de tecido.
- **A Aliança:** os heróis caídos, desacordados e sem violência gráfica. São Capitão Cometa, Aurora, Vento, Rocha, Lume, Pulso e Sentinela.
- **Cenário:** a Torre da Aliança em ruínas, com arco quebrado, letreiro faltando letras, colunas caídas, escombros, fogo, fumaça, faíscas e relâmpagos.

## Arquivos
- `rei_riso.mp4`: vídeo final.
- `rei_riso.blend` + `blendcache_rei_riso/`: a cena com a capa já simulada. Mantenha as duas pastas juntas.
- `scripts/tex.py`: gera as estampas, incluindo as 44 expressões do sorriso.
- `scripts/build.py`: monta a cena inteira (bonecos articulados, cenário, luzes, câmera e tecido).
- `scripts/render.py`: renderiza e troca a expressão do Rei Riso quadro a quadro.
- `scripts/post.py`: tremor sincronizado com o áudio, upscale, grade de cor, aberração cromática, cinzas e brasas, grão e fade.
- `scripts/synth2.py`: trilha phonk e efeitos sintetizados.
- `texturas/`, `audio/`, `preview/`: estampas, áudio e quadros de teste.

## Como refazer
```
python3 scripts/tex.py texturas
python3 scripts/build.py -- texturas rei_riso.blend
python3 scripts/render.py -- frames/f_####.png 1-600 40 14 texturas rei_riso.blend
python3 scripts/synth2.py audio risada_curta.mp3
python3 scripts/post.py frames post 1 600 audio/kicks.npy
ffmpeg -framerate 30 -i post/p_%04d.png -i audio/mix_final.wav -c:v libx264 -crf 20 -pix_fmt yuv420p -shortest rei_riso.mp4
```

## Limitações
- Sem GPU: o render é feito em 432×768 e ampliado para 1080×1920.
- Rajadas de vento na capa feitas com gravidade animada, porque os campos de vento não agem no modo sem interface.
- A ElevenLabs estava sem créditos: a trilha e os efeitos foram sintetizados, e só a risada curta é da ElevenLabs.
