import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.db.database import get_connection
from backend.app.shema.schemas import UserCreate, UserResponse
from backend.app.options.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


def connection_dependency():
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


ConnectionDep = Annotated[sqlite3.Connection, Depends(connection_dependency)]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register_user(user: UserCreate, connection: ConnectionDep):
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
    return UserResponse.model_validate(dict(row))
