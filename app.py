
import os
import sqlite3
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

# Twilio (for TwiML response + optional signature validation)
from twilio.twiml.messaging_response import MessagingResponse
from twilio.request_validator import RequestValidator

DB_PATH = os.getenv("DB_PATH", "assets.db")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")  # optional but recommended
TRUST_TWILIO_SIGNATURE = os.getenv("TRUST_TWILIO_SIGNATURE", "false").lower() == "true"

app = FastAPI(title="Assets API + WhatsApp Webhook", version="1.0")

# CORS (optional; useful if you call API from a web frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- Helpers ----------------
TAG_CANDIDATES = ["Tag number", "Tag Number", "tag", "Tag", "الوسم", "رقم البطاقة", "باركود"]
ASSET_ID_CANDIDATES = ["Unique Asset Number in the entity", "Unique Asset Number", "رقم الأصل الفريد", "الرقم التسلسلي"]

def pick_existing_column(conn, candidates):
    cur = conn.execute("PRAGMA table_info(assets)")
    cols = [r[1] for r in cur.fetchall()]
    for c in candidates:
        if c in cols:
            return c
    # try case-insensitive contains match
    low = [x.lower() for x in cols]
    for cand in candidates:
        for i, name in enumerate(low):
            if cand.lower() in name:
                return cols[i]
    return None

def query_asset_by_tag(tag: str):
    tag = (tag or "").strip()
    if not tag:
        return None
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        tag_col = pick_existing_column(conn, TAG_CANDIDATES)
        if not tag_col:
            return None
        sql = f"SELECT * FROM assets WHERE CAST([{tag_col}] AS TEXT) = ? LIMIT 1"
        row = conn.execute(sql, (tag,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

# ---------------- Public API ----------------
@app.get("/health")
def health():
    ok = os.path.exists(DB_PATH)
    return {"ok": ok, "db_path": DB_PATH}

@app.get("/asset")
def get_asset(tag: str):
    rec = query_asset_by_tag(tag)
    if not rec:
        raise HTTPException(404, "Asset not found")
    return JSONResponse(rec)

@app.get("/asset_text")
def get_asset_text(tag: str):
    rec = query_asset_by_tag(tag)
    if not rec:
        return PlainTextResponse(f"لم أجد أصل بالوسم: {tag}")
    # Choose a few nice fields to show first
    preferred = [
        "Asset Description",
        "Cost",
        "Net Book Value",
        "City",
        "Region",
        "Unique Asset Number in the entity",
    ]
    lines = [f"تفاصيل الأصل — الوسم: {tag}"]
    for k in preferred:
        if k in rec and str(rec[k]).strip():
            lines.append(f"{k}: {rec[k]}")
    # append the rest (optional)
    lines.append("— باقي الحقول —")
    for k, v in rec.items():
        if k not in preferred:
            lines.append(f"{k}: {v}")
    return PlainTextResponse("\n".join(lines))

# ---------------- Twilio WhatsApp Webhook ----------------
@app.post("/twilio_webhook")
async def twilio_webhook(request: Request, x_twilio_signature: Optional[str] = Header(None)):
    # Optional signature validation (recommended in production)
    if TRUST_TWILIO_SIGNATURE:
        if not (TWILIO_AUTH_TOKEN and x_twilio_signature):
            return Response("Signature validation failed", status_code=403)
        # Build full URL for validator
        url = str(request.url)
        form = dict((await request.form()).items())
        validator = RequestValidator(TWILIO_AUTH_TOKEN)
        if not validator.validate(url, form, x_twilio_signature):
            return Response("Invalid Twilio signature", status_code=403)
        # If valid, continue using 'form' below. If not trusting signature, re-read form later.
        incoming_msg = (form.get("Body") or "").strip()
    else:
        form = await request.form()
        incoming_msg = (form.get("Body") or "").strip()

    resp = MessagingResponse()

    if not incoming_msg:
        resp.message("أرسل رقم الوسم (Tag) لعرض تفاصيل الأصل.")
        return Response(content=str(resp), media_type="application/xml")

    rec = query_asset_by_tag(incoming_msg)
    if not rec:
        resp.message(f"لم أجد أي أصل بالوسم: {incoming_msg}")
        return Response(content=str(resp), media_type="application/xml")

    # Build compact reply
    lines = [f"تفاصيل الأصل — الوسم: {incoming_msg}"]
    important = ["Asset Description","Cost","Net Book Value","City","Unique Asset Number in the entity"]
    for f in important:
        if f in rec and str(rec[f]).strip():
            lines.append(f"{f}: {rec[f]}")
    resp.message("\n".join(lines))
    return Response(content=str(resp), media_type="application/xml")
