import os
from typing import Any

import jwt

SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = os.getenv("ALGORITHM")


def encode(data: dict[str, Any]) -> str:
    '''Подписывает payload JWT с помощью JWT_SECRET и ALGORITHM.'''
    return jwt.encode(payload=data, key=SECRET_KEY, algorithm=ALGORITHM)


def decode(token: str) -> dict[str, Any]:
    '''Проверяет подпись и декодирует JWT.'''
    return jwt.decode(jwt=token, key=SECRET_KEY, algorithms=[ALGORITHM])
