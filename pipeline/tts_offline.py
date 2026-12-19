#!/usr/bin/env python3
"""Voz offline gratuita (Kokoro), para quando a ElevenLabs está sem créditos.

Uso:  python3 pipeline/tts_offline.py episodios/<serie>/<ep>

Gera o mesmo que tts.py: audio/falas/<id>.wav e timeline.json.
- Vozes: pm_santa por padrão. Para outros personagens, em episodio.json:
  "tts": {"vozes_offline": {"lucas": {"voz": "pm_alex", "veloc": 1.0}}}
  (vozes pt-BR do Kokoro: pm_santa, pm_alex, pf_dora). Cada fala aceita
  "veloc" e "filtro_extra" (aplicado ANTES da EQ, a 24 kHz; pode mudar a
  duração, ex. asetrate para engrossar: os tempos são reescalados).
- Tags de emoção ([animado]...) são removidas (o Kokoro não as entende).
- Sincronia: cada frase (cortada em , . ! ? :) é sintetizada separada,
  então o início de cada frase é exato; as palavras são distribuídas
  dentro da frase pelo número de vogais.
- Sem transcrição, "nota_stt" fica null.

Na primeira vez instala kokoro-onnx/soundfile e baixa o modelo (~350 MB,
do GitHub) para ~/.cache/kokoro.
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

CACHE = Path.home() / ".cache" / "kokoro"
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
ARQS = ["kokoro-v1.0.onnx", "voices-v1.0.bin"]
VOZ, VELOC, SR = "pm_santa", 1.08, 24000
EQ = ("highpass=f=70,equalizer=f=180:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.5:g=2,"
      "acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
      "loudnorm=I=-16:TP=-1.5:LRA=11")


def preparar():
    try:
        import kokoro_onnx  # noqa: F401
        import soundfile  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                        "kokoro-onnx", "soundfile"], check=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    for a in ARQS:
        if not (CACHE / a).exists():
            print("baixando", a)
            urllib.request.urlretrieve(BASE + a, CACHE / (a + ".part"))
            (CACHE / (a + ".part")).rename(CACHE / a)


def main(ep_dir: Path):
    preparar()
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro

    k = Kokoro(str(CACHE / ARQS[0]), str(CACHE / ARQS[1]))
    ep = json.loads((ep_dir / "episodio.json").read_text())
    falas_dir = ep_dir / "audio" / "falas"
    falas_dir.mkdir(parents=True, exist_ok=True)

    def aparar(a, lim=0.012):
        idx = np.where(np.abs(a) > lim)[0]
        return a if len(idx) == 0 else a[max(0, idx[0] - 240): idx[-1] + 480]

    def vogais(w):
        return max(1, len(re.findall(r"[aeiouáéíóúâêôãõà]", w.lower())))

    vozes_off = ep.get("tts", {}).get("vozes_offline", {})
    t = float(ep.get("inicio", 0.6))
    linhas = []
    for fala in ep["falas"]:
        txt = re.sub(r"\[[^\]]*\]\s*", "", fala["texto"]).strip()
        partes = [p.strip() for p in re.findall(r"[^,.!?:]+[,.!?:]*", txt) if p.strip(" .")]
        cfg_voz = vozes_off.get(fala["voz"], {})
        voz = cfg_voz.get("voz", VOZ)
        veloc = float(fala.get("veloc", cfg_voz.get("veloc", VELOC)))
        audio, palavras, pos = [], [], 0.0
        for j, p in enumerate(partes):
            s, _ = k.create(p.replace("...", ","), voice=voz, speed=veloc, lang="pt-br")
            s = aparar(np.asarray(s, dtype=np.float32))
            d = len(s) / SR
            ws = p.split()
            pesos = [vogais(w) for w in ws]
            tot, acc = sum(pesos), 0
            for w, pe in zip(ws, pesos):
                i0 = pos + d * acc / tot
                acc += pe
                palavras.append({"p": w, "i": round(t + i0, 3),
                                 "f": round(t + pos + d * acc / tot - 0.02, 3)})
            audio.append(s)
            pos += d
            if j < len(partes) - 1:
                pausa = 0.32 if p.endswith((".", "!", "?", ":")) else 0.12
                audio.append(np.zeros(int(pausa * SR), np.float32))
                pos += pausa
        a = np.concatenate(audio)
        bruto = falas_dir / f"{fala['id']}_bruto.wav"
        sf.write(bruto, a, SR)
        extra = fala.get("filtro_extra") or cfg_voz.get("filtro_extra")
        af = (f"{extra}," if extra else "") + EQ
        wav = falas_dir / f"{fala['id']}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(bruto), "-af", af,
                        "-ar", "48000", "-ac", "1", str(wav)], check=True)
        bruto.unlink()
        d_bruto = len(a) / SR
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                  "format=duration", "-of", "csv=p=0", str(wav)]).strip())
        if abs(d - d_bruto) > 0.05:  # filtro mudou a duração: reescala as palavras
            esc = d / d_bruto
            for w in palavras:
                w["i"] = round(t + (w["i"] - t) * esc, 3)
                w["f"] = round(t + (w["f"] - t) * esc, 3)
        linhas.append({"id": fala["id"], "voz": fala["voz"], "texto": fala["texto"],
                       "legenda": fala.get("legenda", True), "inicio": round(t, 3),
                       "fim": round(t + d, 3), "nota_stt": None, "palavras": palavras})
        print(f"{fala['id']}: {d:.2f}s (offline, {voz})")
        t += d + float(fala.get("pausa_depois", 0.35))

    total = t + float(ep.get("final", 1.5))
    (ep_dir / "timeline.json").write_text(json.dumps(
        {"duracao": round(total, 3), "falas": linhas, "voz": "offline-kokoro"},
        ensure_ascii=False, indent=1))
    print(f"timeline.json: {total:.1f}s, {len(linhas)} falas (voz offline)")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
