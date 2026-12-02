import sqlite3
from typing import Annotated, Any
import os 

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.db.database import get_connection
from backend.app.shema.schemas import TokenResponse, UserCreate, UserLogin, UserResponse
from backend.app.options.jwt_users import decode, encode
from backend.app.options.security import hash_password, verify_password


