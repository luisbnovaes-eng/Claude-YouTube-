#!/usr/bin/env python3
"""Gera as falas de um episódio com ElevenLabs e monta a linha do tempo.

Uso:  python3 pipeline/tts.py episodios/<serie>/<ep>

Lê episodio.json, gera N takes de cada fala (eleven_v3, stability 0),
transcreve cada take com scribe_v1, fica com o take que a transcrição lê
mais fiel ao texto e grava:
  audio/falas/<id>.wav    fala normalizada (48 kHz, mono)
  timeline.json           início/fim de cada fala e de cada palavra (s)

A chave da ElevenLabs é injetada pelo proxy do ambiente; se rodar em outro
lugar, defina ELEVENLABS_API_KEY.
"""
import difflib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import requests

API = "https://api.elevenlabs.io/v1"
KEY = os.environ.get("ELEVENLABS_API_KEY", "proxy-injeta")
H = {"xi-api-key": KEY}


def norm(s: str) -> str:
    s = re.sub(r"\[[^\]]*\]", " ", s)  # tira tags de emoção [sussurrando]
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def tts(voice_id: str, texto: str, cfg: dict, out: Path):
    r = requests.post(
        f"{API}/text-to-speech/{voice_id}",
        params={"output_format": "mp3_44100_128"},
        headers=H,
        json={
            "text": texto,
            "model_id": cfg.get("modelo", "eleven_v3"),
            "voice_settings": {
                "stability": cfg.get("stability", 0.0),
                "similarity_boost": cfg.get("similarity", 0.75),
            },
        },
        timeout=300,
    )
    r.raise_for_status()
    out.write_bytes(r.content)


def stt(arquivo: Path, idioma: str):
    with open(arquivo, "rb") as f:
        r = requests.post(
            f"{API}/speech-to-text",
            headers=H,
            data={"model_id": "scribe_v1", "timestamps_granularity": "word",
                  "language_code": idioma, "tag_audio_events": "false"},
            files={"file": (arquivo.name, f, "audio/mpeg")},
            timeout=300,
        )
    r.raise_for_status()
    j = r.json()
    palavras = [w for w in j.get("words", []) if w.get("type") == "word"]
    return j.get("text", ""), palavras


def dur(arquivo: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(arquivo)])
    return float(out.strip())


def main(ep_dir: Path):
    ep = json.loads((ep_dir / "episodio.json").read_text())
    cfg = ep.get("tts", {})
    takes = int(cfg.get("takes", 2))
    idioma = cfg.get("idioma", "por")
    falas_dir = ep_dir / "audio" / "falas"
    tmp = ep_dir / "audio" / "takes"
    falas_dir.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)

    t = float(ep.get("inicio", 0.6))
    linhas = []
    for fala in ep["falas"]:
        fid = fala["id"]
        voz = ep["vozes"][fala["voz"]]
        alvo = norm(fala["texto"])
        melhor = None
        for k in range(takes):
            mp3 = tmp / f"{fid}_t{k}.mp3"
            if not mp3.exists():
                tts(voz, fala["texto"], cfg, mp3)
            texto_stt, palavras = stt(mp3, idioma)
            nota = difflib.SequenceMatcher(None, alvo, norm(texto_stt)).ratio()
            print(f"{fid} take {k}: {nota:.2f}  «{texto_stt}»")
            if melhor is None or nota > melhor[0]:
                melhor = (nota, mp3, palavras, texto_stt)
            if nota >= 0.97:
                break
        nota, mp3, palavras, texto_stt = melhor
        if nota < 0.85:
            print(f"AVISO {fid}: STT leu «{texto_stt}» — reescreva a fala.",
                  file=sys.stderr)
        wav = falas_dir / f"{fid}.wav"
        filtro = fala.get("filtro_extra", "")
        af = "loudnorm=I=-16:TP=-1.5:LRA=11" + (f",{filtro}" if filtro else "")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3),
                        "-af", af, "-ar", "48000", "-ac", "1", str(wav)],
                       check=True)
        d = dur(wav)
        linhas.append({
            "id": fid, "voz": fala["voz"], "texto": fala["texto"],
            "legenda": fala.get("legenda", True),
            "inicio": round(t, 3), "fim": round(t + d, 3), "nota_stt": round(nota, 3),
            "palavras": [{"p": w["text"], "i": round(t + w["start"], 3),
                          "f": round(t + w["end"], 3)} for w in palavras],
        })
        t += d + float(fala.get("pausa_depois", 0.35))

    total = t + float(ep.get("final", 1.5))
    (ep_dir / "timeline.json").write_text(json.dumps(
        {"duracao": round(total, 3), "falas": linhas}, ensure_ascii=False, indent=1))
    print(f"timeline.json: {total:.1f}s, {len(linhas)} falas")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
