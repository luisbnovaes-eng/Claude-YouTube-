#!/usr/bin/env python3
"""Roda UMA VEZ no seu computador para autorizar o upload no seu canal.

  pip install google-auth-oauthlib
  python3 obter_token.py caminho/do/client_secret.json

Abre o navegador, você entra na conta do canal e autoriza. No fim ele
mostra os três valores para colar nos segredos do repositório no GitHub
(Settings → Secrets and variables → Actions):
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Não cole esses valores em conversas nem em arquivos do repositório.
"""
import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

ESCOPOS = ["https://www.googleapis.com/auth/youtube.upload"]

arq = sys.argv[1] if len(sys.argv) > 1 else "client_secret.json"
flow = InstalledAppFlow.from_client_secrets_file(arq, ESCOPOS)
cred = flow.run_local_server(port=0, access_type="offline", prompt="consent")
dados = json.load(open(arq))
dados = dados.get("installed") or dados.get("web")
print("\nCole estes três segredos no GitHub:\n")
print("YT_CLIENT_ID     =", dados["client_id"])
print("YT_CLIENT_SECRET =", dados["client_secret"])
print("YT_REFRESH_TOKEN =", cred.refresh_token)
