#!/usr/bin/env python3
"""Publica no YouTube tudo o que está em fila/ e move para publicados/.

Roda no GitHub Actions com três segredos do repositório:
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN  (ver pipeline/obter_token.py)

meta.json de cada vídeo:
  titulo, descricao, tags[], categoria ("24" entretenimento),
  privacidade ("public" | "unlisted" | "private"),
  publicar_em (opcional, ISO 8601 ex. "2026-12-10T18:00:00-03:00": agenda),
  feito_para_criancas (bool), conteudo_sintetico (bool, rótulo de IA)
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
FILA, FEITOS = RAIZ / "fila", RAIZ / "publicados"


def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token"}, timeout=60)
    r.raise_for_status()
    return r.json()["access_token"]


def enviar(pasta: Path, tk: str) -> dict:
    m = json.loads((pasta / "meta.json").read_text())
    status = {
        "privacyStatus": m.get("privacidade", "public"),
        "selfDeclaredMadeForKids": bool(m.get("feito_para_criancas", False)),
        "containsSyntheticMedia": bool(m.get("conteudo_sintetico", True)),
    }
    if m.get("publicar_em"):
        status["privacyStatus"] = "private"  # exigido pela API para agendar
        status["publishAt"] = m["publicar_em"]
    corpo = {
        "snippet": {"title": m["titulo"][:100], "description": m.get("descricao", "")[:5000],
                    "tags": m.get("tags", []), "categoryId": str(m.get("categoria", "24")),
                    "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"},
        "status": status,
    }
    video = pasta / "video.mp4"
    h = {"Authorization": f"Bearer {tk}"}
    ini = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={**h, "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4",
                 "X-Upload-Content-Length": str(video.stat().st_size)},
        json=corpo, timeout=60)
    ini.raise_for_status()
    url = ini.headers["Location"]
    for tentativa in range(5):
        try:
            with open(video, "rb") as f:
                r = requests.put(url, data=f, headers={**h, "Content-Type": "video/mp4"},
                                 timeout=1800)
            if r.status_code in (200, 201):
                break
            print("resposta", r.status_code, r.text[:300])
        except requests.RequestException as e:
            print("falha de rede:", e)
        time.sleep(10 * (tentativa + 1))
    else:
        raise RuntimeError("upload não concluiu")
    vid = r.json()["id"]

    capa = pasta / "capa.jpg"
    if capa.exists():  # exige canal verificado; Shorts ignoram
        rc = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
                           params={"videoId": vid},
                           headers={**h, "Content-Type": "image/jpeg"},
                           data=capa.read_bytes(), timeout=120)
        if rc.status_code >= 300:
            print("thumbnail não aplicada:", rc.status_code, rc.text[:200])
    return {"id": vid, "url": f"https://youtu.be/{vid}", "status": status}


def main():
    pastas = sorted(p for p in FILA.iterdir() if (p / "meta.json").exists()) if FILA.exists() else []
    if not pastas:
        print("fila vazia")
        return
    tk = token()
    falhas = 0
    for p in pastas:
        print("Publicando", p.name)
        try:
            res = enviar(p, tk)
        except Exception as e:  # segue para os outros
            print("ERRO", p.name, e)
            falhas += 1
            continue
        print("OK", res["url"])
        dest = FEITOS / p.name
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy(p / "meta.json", dest / "meta.json")
        (dest / "resultado.json").write_text(json.dumps(res, indent=1))
        shutil.rmtree(p)  # o mp4 sai da fila (fica no histórico do git)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
