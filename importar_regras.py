"""Importa as regras do painel legado sem mensagens, com envios desativados."""

import sqlite3, sys, secrets, re
from pathlib import Path
from painel import norm
from armazenamento import db, init, ident, seal

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python importar_regras.py caminho/para/fila.db")
    src = Path(sys.argv[1]).resolve(strict=True)
    old = sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)
    old.row_factory = sqlite3.Row
    old.execute("PRAGMA trusted_schema=OFF")
    init()
    count = 0
    with db() as q:
        for row in old.execute("SELECT * FROM respostas"):
            r = dict(row)
            frase = r["frase"].strip()
            if not (
                0 < len(frase) <= 500
                and 0 < len(r["texto"].strip()) <= 3000
                and (
                    r["telefone"] == "remetente"
                    or re.fullmatch("[1-9][0-9]{7,14}", r["telefone"])
                )
            ):
                continue
            rid = secrets.token_hex(16)
            obj = dict(
                id=rid,
                frase=frase,
                texto=r["texto"],
                telefone=r["telefone"],
                contem=bool(r.get("contem")),
                ativa=False,
            )
            count += q(
                "INSERT INTO regras VALUES(?,?,?) ON CONFLICT DO NOTHING",
                (rid, seal(obj), ident("regra:" + norm(frase))),
            ).rowcount
    old.close()
    print(
        count, "regra(s) importada(s) e pausada(s). Duplicadas ou inválidas ignoradas."
    )
