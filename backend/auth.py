from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Header
import bcrypt
import jwt

SECRET_KEY = "sage-symbolic-ai-guided-education-secret-key-2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 168  # 7 days

# bcrypt hard-limits passwords to 72 bytes.
_MAX_PW_BYTES = 72


def _encode(password: str) -> bytes:
    """Encode password to bytes, truncated to 72-byte bcrypt limit."""
    encoded = password.encode("utf-8")
    return encoded[:_MAX_PW_BYTES]


def hash_password(password: str) -> str:
    """Hash a password using bcrypt directly (bypasses passlib)."""
    hashed = bcrypt.hashpw(_encode(password), bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its bcrypt hash."""
    try:
        return bcrypt.checkpw(_encode(plain_password), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def get_current_user_from_token(token: str) -> dict | None:
    if token and token.startswith("Bearer "):
        token = token[7:]
    return decode_access_token(token)


def get_current_user(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user_data = get_current_user_from_token(authorization)
    if not user_data:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user_data
