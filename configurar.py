import os, secrets, getpass, sys
from pathlib import Path
from cryptography.fernet import Fernet
from werkzeug.security import generate_password_hash


def senha(nome):
    s = getpass.getpass("Senha de " + nome + " (mínimo 14 caracteres): ")
    if len(s) < 14 or len(s) > 128 or s != getpass.getpass("Confirme: "):
        raise SystemExit("Tamanho inválido ou confirmação diferente.")
    return generate_password_hash(s, method="scrypt:32768:8:3")


if __name__ == "__main__":
    os.umask(0o077)
    if "--hash" in sys.argv:
        print(senha("usuário"))
        raise SystemExit
    root = Path(__file__).resolve().parent
    a, b = root / ".env", root / "ponte" / ".env"
    if a.exists() or b.exists():
        raise SystemExit(
            "Arquivo .env existente. Use pasta nova. Para rotacionar senha execute configurar.py --hash."
        )
    admin = senha("admin")
    leitor = (
        senha("leitor")
        if input("Habilitar leitor com acesso a todas as mensagens? [s/N] ").lower()
        == "s"
        else ""
    )
    ponte = secrets.token_urlsafe(48)
    with a.open("x", encoding="utf8") as f:
        f.write(
            f"ADMIN_HASH='{admin}'\nLEITOR_HASH='{leitor}'\nCHAVE_DADOS={Fernet.generate_key().decode()}\nPONTE_TOKEN={ponte}\nRETENCAO_DIAS=7\nGRUPOS=0\nURL_GESTAO=\nTOKEN_GESTAO=\n"
        )
    with b.open("x", encoding="utf8") as f:
        f.write(
            f"PONTE_TOKEN={ponte}\nPAINEL=http://127.0.0.1:5050\nCHROME_PATH=\nRESPOSTA_AUTOMATICA=0\n"
        )
    print("Configuração criada. Proteja os dois arquivos .env.")
