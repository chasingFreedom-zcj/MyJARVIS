from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

_password_hasher = PasswordHash((Argon2Hasher(),))


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("密码不能为空")

    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    if not password or not password_hash:
        return False

    try:
        return _password_hasher.verify(password, password_hash)
    except Exception:
        return False
