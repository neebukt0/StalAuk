import sqlite3
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.db.database import get_connection
from backend.app.shema.schemas import TokenResponse, UserCreate, UserLogin, UserResponse
from backend.app.options.jwt_users import decode, encode
from backend.app.options.security import hash_password, verify_password

router = APIRouter(prefix="/users", tags=["users"])


def connection_dependency():
    '''Открывает соединение с SQLite на время запроса и закрывает его после ответа.'''
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


ConnectionDep = Annotated[sqlite3.Connection, Depends(connection_dependency)]
bearer_scheme = HTTPBearer(auto_error=False)


def auth_required(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict[str, Any]:
    '''Проверяет Bearer-токен и возвращает данные пользователя; без токена — 401.'''
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    try:
        decoded_jwt = decode(credentials.credentials)
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from error

    if decoded_jwt.get("id") is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    return decoded_jwt


def optional_auth(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict[str, Any] | None:
    '''Проверяет Bearer-токен, но при отсутствии или ошибке возвращает None.'''
    if credentials is None:
        return None
    try:
        decoded_jwt = decode(credentials.credentials)
    except Exception:
        return None
    return decoded_jwt if decoded_jwt.get("id") is not None else None


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register_user(user: UserCreate, connection: ConnectionDep):
    '''Создаёт пользователя, хеширует пароль bcrypt и возвращает JWT; дубликаты — 409.'''
    password_hash = hash_password(user.password)

    try:
        cursor = connection.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            (user.email, user.username, password_hash),
        )
        connection.commit()
    except sqlite3.IntegrityError as error:
        connection.rollback()
        if "email" in str(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            ) from error
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        ) from error

    row = connection.execute(
        "SELECT id, email, username, created_at FROM users WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    user = UserResponse.model_validate(dict(row))
    token = encode({"username": user.username, "id": user.id})
    return TokenResponse(access_token=token, user=user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
)
def login_user(user: UserLogin, connection: ConnectionDep):
    '''Проверяет email и пароль и возвращает JWT; неверные данные — 401.'''
    row = connection.execute(
        "SELECT id, email, username, password_hash, created_at FROM users WHERE email = ?",
        (user.email,),
    ).fetchone()
    if row is None or not verify_password(user.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    response_user = UserResponse.model_validate(dict(row))
    token = encode({"username": response_user.username, "id": response_user.id})
    return TokenResponse(access_token=token, user=response_user)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
)
def read_current_user(
    decoded_jwt: Annotated[dict[str, Any], Depends(auth_required)],
    connection: ConnectionDep,
):
    '''Возвращает данные текущего пользователя по id из JWT.'''
    row = connection.execute(
        "SELECT id, email, username, created_at FROM users WHERE id = ?",
        (decoded_jwt["id"],),
    ).fetchone()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return UserResponse.model_validate(dict(row))
