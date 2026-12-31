import os
import re
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(docs_url=None, redoc_url=None)


@app.exception_handler(RequestValidationError)
async def bad_request(request, exc):
    # Never echo pasted text, even on a validation failure.
    return JSONResponse({"detail": "Use 1–150 pages and a query of 1–300 characters."}, status_code=422)


def database():
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10, prepare_threshold=None)


@app.on_event("startup")
def setup():
    with database() as db:
        db.execute("SELECT pg_advisory_xact_lock(679208)")
        db.execute("CREATE TABLE IF NOT EXISTS daily_usage(day date PRIMARY KEY, total bigint NOT NULL)")


@app.get("/api/health")
def health():
    with database() as db:
        db.execute("SELECT total FROM daily_usage LIMIT 1")
    return {"status": "ok", "database": "connected"}


def record():
    with database() as db:
        db.execute("""INSERT INTO daily_usage VALUES((now() at time zone 'utc')::date, 1)
                      ON CONFLICT (day) DO UPDATE SET total=daily_usage.total+1""")


import sqlite3
from contextlib import closing


class Input(BaseModel):
    pages: list[str] = Field(max_length=150, min_length=1)
    query: str = Field(min_length=1, max_length=300)


@app.post("/api/search")
def search(data: Input):
    if sum(map(len, data.pages)) > 500000:
        raise HTTPException(413, "Document too long")
    if not any(page.strip() for page in data.pages):
        raise HTTPException(422, "No readable text. Run OCR on scanned pages first.")
    terms = list(dict.fromkeys(re.findall(r"[^\W_]+", data.query.lower())))[:24]
    if not terms:
        return []
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE passages USING fts5(body, page UNINDEXED, ordinal UNINDEXED)")
        for page, text in enumerate(data.pages, 1):
            db.executemany("INSERT INTO passages VALUES(?,?,?)", (
                (text[j:j + 750].strip(), page, j // 640 + 1) for j in range(0, len(text), 640)))
        query = " OR ".join('"' + term + '"' for term in terms)
        hits = db.execute("""SELECT body, page, ordinal FROM passages WHERE passages MATCH ?
                             ORDER BY rank LIMIT 6""", (query,)).fetchall()
    try:
        record()
    except (psycopg.Error, KeyError):
        raise HTTPException(503, "Usage counter unavailable. Please retry shortly.") from None
    return [{"text": text, "page": page, "passage": n} for text, page, n in hits]


app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))
