#!/usr/bin/env python3
"""Monta um episódio do começo ao fim e coloca na fila de publicação.

Uso:  python3 pipeline/build.py episodios/<serie>/<ep> [--sem-tts] [--offline]

1. tts.py      falas + timeline.json   (pula com --sem-tts se já existir)
               Usa tts_offline.py (Kokoro) se passar --offline, se
               episodio.json tiver "tts": {"offline": true}, ou se a
               ElevenLabs não tiver créditos para as falas.
2. render.js   video_mudo.mp4 + capa.jpg
3. mix.py      audio/mix.wav
4. junta tudo  fila/<slug>/video.mp4, capa.jpg, meta.json

Depois é só `git add fila && git commit && git push`: o GitHub Actions
publica no YouTube (.github/workflows/publicar.yml).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def run(*cmd):
    print("→", " ".join(map(str, cmd)))
    subprocess.run(list(map(str, cmd)), check=True, cwd=RAIZ)


def creditos_elevenlabs():
    """Caracteres que ainda restam no plano (None se não deu para checar)."""
    try:
        import os
        import requests
        r = requests.get("https://api.elevenlabs.io/v1/user/subscription",
                         headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy-injeta")},
                         timeout=30)
        r.raise_for_status()
        j = r.json()
        return j["character_limit"] - j["character_count"]
    except Exception as e:  # sem rede/sem chave: tenta a ElevenLabs mesmo
        print("não deu para checar créditos da ElevenLabs:", e)
        return None


def usar_offline(ep):
    if "--offline" in sys.argv or ep.get("tts", {}).get("offline") is True:
        return True
    precisa = sum(len(f["texto"]) for f in ep["falas"]) * int(ep.get("tts", {}).get("takes", 2))
    resta = creditos_elevenlabs()
    if resta is not None and resta < precisa:
        print(f"ElevenLabs sem créditos ({resta} < {precisa}): usando voz offline.")
        return True
    return False


def main():
    ep_dir = Path(sys.argv[1]).resolve()
    ep = json.loads((ep_dir / "episodio.json").read_text())
    if "--sem-tts" not in sys.argv or not (ep_dir / "timeline.json").exists():
        script = "pipeline/tts_offline.py" if usar_offline(ep) else "pipeline/tts.py"
        run(sys.executable, script, ep_dir)
    musica = ep.get("musica")
    if musica and not (ep_dir / "audio" / musica["arquivo"]).exists():
        print("música não encontrada: usando canal/musica/padrao.mp3")
        (ep_dir / "audio").mkdir(parents=True, exist_ok=True)
        shutil.copy(RAIZ / "canal" / "musica" / "padrao.mp3", ep_dir / "audio" / musica["arquivo"])
    run("node", "pipeline/render.js", ep_dir)
    run(sys.executable, "pipeline/mix.py", ep_dir)

    slug = ep.get("slug") or f"{ep_dir.parent.name}-{ep_dir.name}"
    destino = RAIZ / "fila" / slug
    destino.mkdir(parents=True, exist_ok=True)
    run("ffmpeg", "-y", "-loglevel", "error", "-i", ep_dir / "video_mudo.mp4",
        "-i", ep_dir / "audio" / "mix.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", destino / "video.mp4")
    if (ep_dir / "capa.jpg").exists():
        shutil.copy(ep_dir / "capa.jpg", destino / "capa.jpg")

    yt = dict(ep["youtube"])
    if ep.get("formato", "shorts") == "shorts" and "#shorts" not in yt["titulo"].lower():
        yt["descricao"] = yt.get("descricao", "") + "\n\n#shorts"
    (destino / "meta.json").write_text(json.dumps(yt, ensure_ascii=False, indent=1))

    tamanho = (destino / "video.mp4").stat().st_size / 1e6
    print(f"\nPronto: fila/{slug}/video.mp4 ({tamanho:.1f} MB)")
    if tamanho > 95:
        print("AVISO: acima de 95 MB o GitHub recusa o arquivo; reduza (crf maior).")


if __name__ == "__main__":
    main()
