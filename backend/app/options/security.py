import bcrypt


def hash_password(password: str) -> str:
    '''Хеширует пароль через bcrypt со случайной солью.'''
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    '''Сравнивает пароль с bcrypt-хешем.'''
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
