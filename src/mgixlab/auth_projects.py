from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import sqlite3
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "mgixlab.db"
SECRET_PATH = DATA_DIR / ".secret_key"

router = APIRouter(prefix="/api", tags=["auth", "projects"])


def _load_dotenv() -> None:
    env_file = ROOT_DIR / ".env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


def _get_secret_key() -> bytes:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    env_secret = os.environ.get("MGIXLAB_SECRET_KEY", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    if SECRET_PATH.exists():
        return SECRET_PATH.read_text(encoding="utf-8").strip().encode("utf-8")
    generated = secrets.token_hex(32)
    SECRET_PATH.write_text(generated, encoding="utf-8")
    return generated.encode("utf-8")


SECRET_KEY = _get_secret_key()


def _db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    with _db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS otp_challenges (
                email TEXT PRIMARY KEY,
                otp_hash TEXT NOT NULL,
                expires_at REAL NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                verified_token TEXT,
                verified_expires_at REAL
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Engineer',
                organization TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                circuit_json TEXT NOT NULL,
                component_count INTEGER NOT NULL DEFAULT 0,
                wire_count INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            """
        )


init_db()


def _normalize_email(email: str) -> str:
    cleaned = (email or "").strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    return cleaned


def _hash_otp(email: str, otp: str) -> str:
    return hmac.new(SECRET_KEY, f"{email}:{otp}".encode("utf-8"), hashlib.sha256).hexdigest()


def _hash_password(password: str, salt_hex: str | None = None) -> str:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, _ = stored.split("$", 1)
        return hmac.compare_digest(_hash_password(password, salt_hex), stored)
    except Exception:
        return False


def _issue_session_token(user_id: int, email: str) -> str:
    exp = int(time.time()) + 30 * 86400
    payload = f"{user_id}:{email}:{exp}"
    sig = hmac.new(SECRET_KEY, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def _parse_session_token(token: str) -> int:
    try:
        user_id_str, email, exp_str, sig = token.strip().split(":", 3)
        payload = f"{user_id_str}:{email}:{exp_str}"
        expected = hmac.new(SECRET_KEY, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError("Invalid signature")
        if int(exp_str) < int(time.time()):
            raise ValueError("Token expired")
        return int(user_id_str)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please sign in again.") from exc


def _send_otp_email(email: str, otp: str) -> bool:
    host = os.environ.get("SMTP_HOST", "").strip()
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASS", "").strip()
    port = int(os.environ.get("SMTP_PORT", "587"))
    sender = os.environ.get("SMTP_FROM", user).strip()

    if not (host and user and password):
        print(f"[MGIXLAB OTP] Verification code for {email}: {otp}")
        return False

    msg = EmailMessage()
    msg["Subject"] = f"{otp} is your MGIXLAB verification code"
    msg["From"] = sender
    msg["To"] = email
    msg.set_content(
        f"Your MGIXLAB account verification code is: {otp}\n\n"
        "This code expires in 10 minutes. If you did not request this, you can ignore this email."
    )

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return True


def _get_current_user(authorization: str | None = Header(default=None)) -> sqlite3.Row:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required.")
    token = authorization.split(" ", 1)[1].strip()
    user_id = _parse_session_token(token)
    with _db() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, role, organization, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Account not found.")
    return row


class RequestOtpIn(BaseModel):
    email: str


class VerifyOtpIn(BaseModel):
    email: str
    otp: str


class RegisterIn(BaseModel):
    email: str
    registration_token: str
    full_name: str
    password: str
    role: str = "Engineer"
    organization: str = ""


class LoginIn(BaseModel):
    email: str
    password: str


class ProjectIn(BaseModel):
    title: str
    description: str = ""
    circuit: dict[str, Any]


@router.post("/auth/request-otp")
def request_otp(body: RequestOtpIn) -> dict[str, Any]:
    email = _normalize_email(body.email)
    with _db() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="An account with this email already exists. Please sign in.")

        otp = f"{secrets.randbelow(1_000_000):06d}"
        expires_at = time.time() + 600
        conn.execute(
            """
            INSERT INTO otp_challenges (email, otp_hash, expires_at, attempts, verified_token, verified_expires_at)
            VALUES (?, ?, ?, 0, NULL, NULL)
            ON CONFLICT(email) DO UPDATE SET
                otp_hash = excluded.otp_hash,
                expires_at = excluded.expires_at,
                attempts = 0,
                verified_token = NULL,
                verified_expires_at = NULL
            """,
            (email, _hash_otp(email, otp), expires_at),
        )

    sent_via_smtp = False
    try:
        sent_via_smtp = _send_otp_email(email, otp)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to send OTP email: {exc}") from exc

    resp: dict[str, Any] = {
        "ok": True,
        "email": email,
        "sent_via_smtp": sent_via_smtp,
        "message": (
            f"6-digit OTP sent to {email}."
            if sent_via_smtp
            else "SMTP not configured yet — use the development OTP code shown below."
        ),
    }
    if not sent_via_smtp:
        resp["dev_otp"] = otp
    return resp


@router.post("/auth/verify-otp")
def verify_otp(body: VerifyOtpIn) -> dict[str, Any]:
    email = _normalize_email(body.email)
    otp = (body.otp or "").strip()
    if len(otp) != 6 or not otp.isdigit():
        raise HTTPException(status_code=400, detail="Enter the 6-digit numeric OTP.")

    with _db() as conn:
        row = conn.execute("SELECT * FROM otp_challenges WHERE email = ?", (email,)).fetchone()
        if not row:
            raise HTTPException(status_code=400, detail="No OTP requested for this email.")
        if row["expires_at"] < time.time():
            raise HTTPException(status_code=400, detail="OTP has expired. Please request a new code.")
        if row["attempts"] >= 5:
            raise HTTPException(status_code=429, detail="Too many incorrect attempts. Request a new OTP.")

        if not hmac.compare_digest(row["otp_hash"], _hash_otp(email, otp)):
            conn.execute("UPDATE otp_challenges SET attempts = attempts + 1 WHERE email = ?", (email,))
            raise HTTPException(status_code=400, detail="Incorrect OTP code. Please try again.")

        reg_token = secrets.token_urlsafe(32)
        conn.execute(
            "UPDATE otp_challenges SET verified_token = ?, verified_expires_at = ? WHERE email = ?",
            (reg_token, time.time() + 1800, email),
        )

    return {"ok": True, "email": email, "registration_token": reg_token}


@router.post("/auth/register")
def complete_registration(body: RegisterIn) -> dict[str, Any]:
    email = _normalize_email(body.email)
    full_name = (body.full_name or "").strip()
    if len(full_name) < 2:
        raise HTTPException(status_code=400, detail="Please enter your full name.")
    if len(body.password or "") < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    with _db() as conn:
        chal = conn.execute("SELECT * FROM otp_challenges WHERE email = ?", (email,)).fetchone()
        if (
            not chal
            or not chal["verified_token"]
            or not hmac.compare_digest(chal["verified_token"], body.registration_token.strip())
            or (chal["verified_expires_at"] or 0) < time.time()
        ):
            raise HTTPException(status_code=400, detail="Email verification expired. Please verify your OTP again.")

        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Account already exists. Please sign in.")

        now = time.time()
        cur = conn.execute(
            """
            INSERT INTO users (email, full_name, role, organization, password_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                email,
                full_name,
                (body.role or "Engineer").strip(),
                (body.organization or "").strip(),
                _hash_password(body.password),
                now,
            ),
        )
        user_id = int(cur.lastrowid)
        conn.execute("DELETE FROM otp_challenges WHERE email = ?", (email,))

    token = _issue_session_token(user_id, email)
    return {
        "ok": True,
        "token": token,
        "user": {
            "id": user_id,
            "email": email,
            "full_name": full_name,
            "role": (body.role or "Engineer").strip(),
            "organization": (body.organization or "").strip(),
        },
    }


@router.post("/auth/login")
def login(body: LoginIn) -> dict[str, Any]:
    email = _normalize_email(body.email)
    with _db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not user or not _verify_password(body.password or "", user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = _issue_session_token(int(user["id"]), email)
    return {
        "ok": True,
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
            "organization": user["organization"],
        },
    }


@router.get("/auth/me")
def me(user: sqlite3.Row = Depends(_get_current_user)) -> dict[str, Any]:
    return {"user": dict(user)}


@router.get("/projects")
def list_projects(user: sqlite3.Row = Depends(_get_current_user)) -> dict[str, Any]:
    with _db() as conn:
        rows = conn.execute(
            """
            SELECT id, title, description, component_count, wire_count, created_at, updated_at
            FROM projects
            WHERE user_id = ?
            ORDER BY updated_at DESC
            """,
            (user["id"],),
        ).fetchall()
    return {"projects": [dict(r) for r in rows]}


@router.post("/projects")
def create_project(body: ProjectIn, user: sqlite3.Row = Depends(_get_current_user)) -> dict[str, Any]:
    title = (body.title or "Untitled Circuit").strip() or "Untitled Circuit"
    comps = body.circuit.get("components") or []
    wires = body.circuit.get("wires") or []
    now = time.time()
    with _db() as conn:
        cur = conn.execute(
            """
            INSERT INTO projects (user_id, title, description, circuit_json, component_count, wire_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                title,
                (body.description or "").strip(),
                json.dumps(body.circuit),
                len(comps),
                len(wires),
                now,
                now,
            ),
        )
        pid = int(cur.lastrowid)
    return {
        "project": {
            "id": pid,
            "title": title,
            "description": (body.description or "").strip(),
            "component_count": len(comps),
            "wire_count": len(wires),
            "created_at": now,
            "updated_at": now,
        }
    }


@router.get("/projects/{project_id}")
def get_project(project_id: int, user: sqlite3.Row = Depends(_get_current_user)) -> dict[str, Any]:
    with _db() as conn:
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ? AND user_id = ?",
            (project_id, user["id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Project not found.")
    data = dict(row)
    data["circuit"] = json.loads(data.pop("circuit_json"))
    return {"project": data}


@router.put("/projects/{project_id}")
def update_project(project_id: int, body: ProjectIn, user: sqlite3.Row = Depends(_get_current_user)) -> dict[str, Any]:
    title = (body.title or "Untitled Circuit").strip() or "Untitled Circuit"
    comps = body.circuit.get("components") or []
    wires = body.circuit.get("wires") or []
    now = time.time()
    with _db() as conn:
        cur = conn.execute(
            """
            UPDATE projects
            SET title = ?, description = ?, circuit_json = ?, component_count = ?, wire_count = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                title,
                (body.description or "").strip(),
                json.dumps(body.circuit),
                len(comps),
                len(wires),
                now,
                project_id,
                user["id"],
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found.")
    return {
        "project": {
            "id": project_id,
            "title": title,
            "description": (body.description or "").strip(),
            "component_count": len(comps),
            "wire_count": len(wires),
            "updated_at": now,
        }
    }


@router.delete("/projects/{project_id}")
def delete_project(project_id: int, user: sqlite3.Row = Depends(_get_current_user)) -> dict[str, Any]:
    with _db() as conn:
        cur = conn.execute(
            "DELETE FROM projects WHERE id = ? AND user_id = ?",
            (project_id, user["id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found.")
    return {"ok": True}
