from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, FileResponse, StreamingResponse
from pydantic import BaseModel, HttpUrl
import io
import string
import secrets
import qrcode
from database import get_connection, init_db

app = FastAPI()
init_db()

RESERVED_CODES = {"add", "docs", "openapi.json", "redoc", "qr", "stats", "admin"}


class LinkItem(BaseModel):
    url: HttpUrl
    custom_code: str | None = None


def generate_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


@app.get("/")
def main_page():
    return FileResponse("index.html")


@app.post("/add")
def add_link(item: LinkItem, request: Request):
    base_url = str(request.base_url).rstrip("/")
    now = datetime.now(timezone.utc)
    with get_connection() as conn:
        if item.custom_code and item.custom_code.strip():
            code = item.custom_code.strip()
            if code in RESERVED_CODES:
                raise HTTPException(status_code=400, detail="This code is reserved")
        else:
            row = conn.execute(
                "SELECT code, url, expires_at FROM links WHERE url=%s AND expires_at > %s",
                (str(item.url), now),
            ).fetchone()
            if row:
                return {
                    "short_code": row[0],
                    "short_url": f"{base_url}/{row[0]}",
                    "original_url": row[1],
                    "expires_at": row[2].isoformat(),
                }
            code = generate_code()

        existing = conn.execute(
            "SELECT expires_at FROM links WHERE code=%s", (code,)
        ).fetchone()
        if existing:
            if existing[0] > now:
                raise HTTPException(status_code=400, detail="Code already exists")
            conn.execute("DELETE FROM links WHERE code=%s", (code,))

        row = conn.execute(
            """
            INSERT INTO links (code, url, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '30 days')
            RETURNING expires_at
            """,
            (code, str(item.url)),
        ).fetchone()
        return {
            "short_code": code,
            "short_url": f"{base_url}/{code}",
            "original_url": str(item.url),
            "expires_at": row[0].isoformat(),
        }


@app.get("/stats/{code}")
def get_stats(code: str, request: Request):
    base_url = str(request.base_url).rstrip("/")
    now = datetime.now(timezone.utc)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT url, clicks, expires_at FROM links WHERE code = %s",
            (code,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Link not found")
        if row[2] <= now:
            conn.execute("DELETE FROM links WHERE code = %s", (code,))
            raise HTTPException(status_code=410, detail="Link has expired")

    return {
        "short_code": code,
        "short_url": f"{base_url}/{code}",
        "original_url": row[0],
        "clicks": row[1],
        "expires_at": row[2].isoformat(),
    }


@app.get("/qr/{code}")
def get_qr(code: str, request: Request):
    now = datetime.now(timezone.utc)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT expires_at FROM links WHERE code = %s", (code,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Link not found")
        if row[0] <= now:
            conn.execute("DELETE FROM links WHERE code = %s", (code,))
            raise HTTPException(status_code=410, detail="Link has expired")

    short_url = f"{str(request.base_url).rstrip('/')}/{code}"
    img = qrcode.make(short_url)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    return StreamingResponse(buf, media_type="image/png")

@app.get("/admin/db")
def inspect_db(key: str = ""):
    if key != "deviant2026":
        raise HTTPException(status_code=403, detail="Forbidden")
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT code, url, clicks, expires_at FROM links ORDER BY expires_at DESC"
        ).fetchall()
    return [
        {
            "code": r[0],
            "url": r[1],
            "clicks": r[2],
            "expires_at": r[3].isoformat(),
        }
        for r in rows
    ]


@app.get("/{code}")
def say_code(code: str):
    now = datetime.now(timezone.utc)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT url, expires_at FROM links WHERE code = %s",
            (code,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Link not found")
        if row[1] <= now:
            conn.execute("DELETE FROM links WHERE code = %s", (code,))
            raise HTTPException(status_code=410, detail="Link has expired")

        conn.execute("UPDATE links SET clicks = clicks + 1 WHERE code = %s", (code,))
    return RedirectResponse(url=row[0])