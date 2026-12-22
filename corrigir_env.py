"""Reparo local para Integrador 3.1. Não exibe segredos nem altera bancos."""

import os, re, secrets, sqlite3, getpass, warnings
from pathlib import Path
from io import StringIO
from cryptography.fernet import Fernet
from dotenv import dotenv_values
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parent
os.umask(0o077)
warnings.simplefilter("error", getpass.GetPassWarning)


def parar(msg):
    raise SystemExit(msg)


def ler(p):
    if p.is_symlink():
        parar("Link de arquivo recusado.")
    raw = p.read_bytes() if p.exists() else b""
    try:
        txt = raw.decode("utf-8-sig")
    except UnicodeError:
        parar("Salve o .env em UTF-8 e tente novamente.")
    return raw, dotenv_values(stream=StringIO(txt), interpolate=False)


def salvar(p, raw, novos):
    if not novos and not raw.startswith(b"\xef\xbb\xbf"):
        return
    if raw:
        backup = p.with_name(".env.backup-" + secrets.token_hex(5))
        with backup.open("xb") as f:
            f.write(raw)
    tmp = p.with_name(".env.tmp-" + secrets.token_hex(5))
    with tmp.open("xb") as f:
        f.write(raw.removeprefix(b"\xef\xbb\xbf"))
        for nome, valor in novos.items():
            f.write(f"\n{nome}='{valor}'\n".encode())
    os.replace(tmp, p)


def main():
    for nome in ("painel.py", "consultas.py", "armazenamento.py", "ponte/consultas.js"):
        if not (ROOT / nome).is_file():
            parar(
                "Confira se o projeto 3.1 está completo e se o reparador está ao lado de painel.py. Falta "
                + nome
            )
    a, b = ROOT / ".env", ROOT / "ponte" / ".env"
    ra, va = ler(a)
    rb, vb = ler(b)
    if (
        any(os.getenv(k) or va.get(k) for k in ("PGHOST", "DATABASE_URL", "RENDER"))
        or os.getenv("NUVEM", va.get("NUVEM")) == "1"
    ):
        parar(
            "Ambiente remoto detectado. Restaure CHAVE_DADOS original pelo gerenciador de segredos do servidor."
        )
    if vb.get("PAINEL") not in (None, "", "http://127.0.0.1:5050"):
        parar("Ponte não local. Confira o .env da ponte antes de prosseguir.")
    for k in ("CHAVE_DADOS", "ADMIN_HASH", "PONTE_TOKEN", "PYTHON_DOTENV_DISABLED"):
        if k in os.environ:
            parar(
                "Variável de sistema detectada: "
                + k
                + ". Revise-a antes do reparo local."
            )
    novos, ponte = {}, {}
    banco = ROOT / "privado.db"
    key = va.get("CHAVE_DADOS")
    if not key:
        if banco.exists() or any(ROOT.glob("privado.db-*")):
            key = getpass.getpass(
                "Banco privado existente. Cole a CHAVE_DADOS ORIGINAL do backup ou pressione Enter para sair: "
            ).strip()
            if not key:
                parar(
                    "Nenhuma alteração. Recupere a chave original antes de continuar."
                )
        else:
            if (
                input(
                    "Primeiro uso local da versão 3, sem banco criptografado anterior? [s/N] "
                )
                .strip()
                .lower()
                != "s"
            ):
                parar("Nenhuma alteração.")
            key = Fernet.generate_key().decode()
        novos["CHAVE_DADOS"] = key
    try:
        cipher = Fernet(key.encode())
        if banco.exists():
            con = sqlite3.connect(banco.as_uri() + "?mode=ro", uri=True)
            try:
                tables = {
                    r[0]
                    for r in con.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                checked = False
                for table in ("mensagens", "regras", "consultas"):
                    if table in tables:
                        row = con.execute(
                            "SELECT corpo FROM " + table + " LIMIT 1"
                        ).fetchone()
                        if row:
                            cipher.decrypt(row[0].encode())
                            checked = True
                if not checked and "CHAVE_DADOS" in novos:
                    print(
                        "Banco sem amostra para validar a chave. Use somente a original."
                    )
            finally:
                con.close()
    except Exception:
        parar("Não foi possível validar a chave ou abrir o banco. Sem alterações.")
    tokens = {v["PONTE_TOKEN"] for v in (va, vb) if v.get("PONTE_TOKEN")}
    token = next(iter(tokens), secrets.token_urlsafe(48))
    if (
        len(tokens) > 1
        or not re.fullmatch(r"[A-Za-z0-9_-]{48,}", token)
        or token == key
    ):
        parar(
            "PONTE_TOKEN divergente ou inválido. Confira os dois .env. Nenhuma alteração."
        )
    if not va.get("PONTE_TOKEN"):
        novos["PONTE_TOKEN"] = token
    if not vb.get("PONTE_TOKEN"):
        ponte["PONTE_TOKEN"] = token
    if not vb.get("PAINEL"):
        ponte["PAINEL"] = "http://127.0.0.1:5050"
    if not va.get("ADMIN_HASH"):
        senha = getpass.getpass("Nova senha do admin (14 a 128 caracteres): ")
        if not 14 <= len(senha) <= 128 or senha != getpass.getpass(
            "Confirme a senha: "
        ):
            parar("Senha inválida ou confirmação diferente. Nenhuma alteração.")
        novos["ADMIN_HASH"] = generate_password_hash(senha, method="scrypt:32768:8:3")
    elif not va["ADMIN_HASH"].startswith("scrypt:"):
        parar("ADMIN_HASH inválido. Confira o arquivo original.")
    salvar(a, ra, novos)
    salvar(b, rb, ponte)
    print(
        "Configuração local verificada. Guarde .env e .env.backup-* em local privado."
    )
    print("Inicie painel.py e, em outro terminal, node ponte/index.js.")


if __name__ == "__main__":
    main()
