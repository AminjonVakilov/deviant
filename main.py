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

RESERVED_CODES = {"links", "add", "docs", "openapi.json", "redoc", "qr"}


class LinkItem(BaseModel):
    url: HttpUrl
    custom_code: str | None = None


def generate_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


@app.get("/")
def main_page():
    return FileResponse("index.html")


@app.get("/links")
def list_machine(request: Request):
    base_url = str(request.base_url).rstrip("/")
    result = []
    with get_connection() as conn:
        rows = conn.execute("SELECT code, url, clicks FROM links").fetchall()
    for code, url, clicks in rows:
        result.append({
            "short_url": f"{base_url}/{code}",
            "short_code": code,
            "original_url": url,
            "clicks": clicks,
        })
    return result


@app.post("/add")
def add_link(item: LinkItem, request: Request):
    base_url = str(request.base_url).rstrip("/")
    with get_connection() as conn:
        if item.custom_code and item.custom_code.strip():
            code = item.custom_code.strip()
            if code in RESERVED_CODES:
                raise HTTPException(status_code=400, detail="This code is reserved")
        else:
            row = conn.execute(
                "SELECT code, url FROM links WHERE url=%s", (str(item.url),)
            ).fetchone()
            if row:
                return {
                    "short_code": row[0],
                    "short_url": f"{base_url}/{row[0]}",
                    "original_url": row[1],
                }
            code = generate_code()

        exists = conn.execute("SELECT 1 FROM links WHERE code=%s", (code,)).fetchone()
        if exists:
            raise HTTPException(status_code=400, detail="Code already exists")

        conn.execute(
            "INSERT INTO links (code, url) VALUES (%s, %s)", (code, str(item.url))
        )
        return {
            "short_code": code,
            "short_url": f"{base_url}/{code}",
            "original_url": str(item.url),
        }


@app.delete("/links/{code}")
def link_delete(code: str):
    with get_connection() as conn:
        row = conn.execute(
            "DELETE FROM links WHERE code=%s RETURNING code",
            (code,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Link not found")
    return {"deleted": code}


@app.get("/qr/{code}")
def get_qr(code: str, request: Request):
    with get_connection() as conn:
        exists = conn.execute("SELECT 1 FROM links WHERE code = %s", (code,)).fetchone()
    if not exists:
        raise HTTPException(status_code=404, detail="Link not found")

    short_url = f"{str(request.base_url).rstrip('/')}/{code}"
    img = qrcode.make(short_url)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    return StreamingResponse(buf, media_type="image/png")


@app.get("/{code}")
def say_code(code: str):
    with get_connection() as conn:
        row = conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE code = %s RETURNING url",
            (code,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Link not found")
    return RedirectResponse(url=row[0])