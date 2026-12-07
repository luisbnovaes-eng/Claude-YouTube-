#!/usr/bin/env python3
"""Mixa vozes + música + efeitos, com a voz sempre por cima.

Uso:  python3 pipeline/mix.py episodios/<serie>/<ep>

- falas posicionadas pelo timeline.json
- música (episodio.json "musica": arquivo em audio/, volume em dB) em loop,
  abaixada automaticamente (sidechain) quando alguém fala
- efeitos (episodio.json "sfx": [{"arquivo", "t", "vol"}]) também abaixados
- saída audio/mix.wav normalizada para -14 LUFS (padrão do YouTube)
"""
import json
import subprocess
import sys
from pathlib import Path


def main(ep_dir: Path):
    ep = json.loads((ep_dir / "episodio.json").read_text())
    tl = json.loads((ep_dir / "timeline.json").read_text())
    total = tl["duracao"]
    a = ep_dir / "audio"

    entradas, filtros = [], []
    vozes = []
    for i, f in enumerate(tl["falas"]):
        entradas += ["-i", str(a / "falas" / f"{f['id']}.wav")]
        ms = int(f["inicio"] * 1000)
        filtros.append(f"[{i}:a]adelay={ms}|{ms},aformat=channel_layouts=stereo[v{i}]")
        vozes.append(f"[v{i}]")
    n = len(vozes)
    filtros.append("".join(vozes) + f"amix=inputs={n}:normalize=0,"
                   f"apad,atrim=0:{total},asplit=2[voz][chave]")

    fundo = []
    idx = n
    musica = ep.get("musica")
    if musica:
        entradas += ["-stream_loop", "-1", "-i", str(a / musica["arquivo"])]
        filtros.append(f"[{idx}:a]atrim=0:{total},volume={musica.get('vol', -18)}dB,"
                       f"afade=t=out:st={max(total - 2, 0)}:d=2,"
                       "aformat=channel_layouts=stereo[mus]")
        fundo.append("[mus]")
        idx += 1
    for j, s in enumerate(ep.get("sfx", [])):
        entradas += ["-i", str(a / s["arquivo"])]
        ms = int(float(s["t"]) * 1000)
        filtros.append(f"[{idx}:a]adelay={ms}|{ms},volume={s.get('vol', -10)}dB,"
                       f"aformat=channel_layouts=stereo[s{j}]")
        fundo.append(f"[s{j}]")
        idx += 1

    if fundo:
        filtros.append("".join(fundo) + f"amix=inputs={len(fundo)}:normalize=0,"
                       f"apad,atrim=0:{total}[bed]")
        # voz abaixa o fundo ~15 dB+ enquanto fala
        filtros.append("[bed][chave]sidechaincompress=threshold=0.02:ratio=12:"
                       "attack=15:release=350:makeup=1[bedd]")
        filtros.append("[voz][bedd]amix=inputs=2:normalize=0[pre]")
    else:
        filtros.append("[chave]anullsink")
        filtros.append("[voz]anull[pre]")
    filtros.append("[pre]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *entradas,
                    "-filter_complex", ";".join(filtros), "-map", "[out]",
                    "-t", str(total), str(a / "mix.wav")], check=True)
    print("audio/mix.wav pronto")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
