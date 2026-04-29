from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx, asyncio, os

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

API_BASE = "https://api.assemblyai.com"

# ── HTML (served at /) ─────────────────────────────────────────────────────────
HTML = open("index.html").read()

@app.get("/", response_class=HTMLResponse)
async def root():
    return HTML

# ── Upload ─────────────────────────────────────────────────────────────────────
@app.post("/upload")
async def upload(api_key: str = Form(...), file: UploadFile = File(...)):
    audio = await file.read()
    async with httpx.AsyncClient(timeout=600) as client:
        r = await client.post(
            f"{API_BASE}/v2/upload",
            content=audio,
            headers={"Authorization": api_key, "Content-Type": "application/octet-stream"},
        )
    if r.status_code != 200:
        raise HTTPException(status_code=r.status_code, detail=r.text)
    return r.json()

# ── Submit job ─────────────────────────────────────────────────────────────────
@app.post("/transcript")
async def transcript(body: dict):
    api_key   = body.get("api_key", "")
    audio_url = body.get("audio_url", "")
    payload   = {
        "audio_url":    audio_url,
        "language_code": "en",
        "speech_model": "best",
        "punctuate":    True,
        "format_text":  True,
        "disfluencies": False,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{API_BASE}/v2/transcript",
            json=payload,
            headers={"Authorization": api_key, "Content-Type": "application/json"},
        )
    if r.status_code != 200:
        raise HTTPException(status_code=r.status_code, detail=r.text)
    return r.json()

# ── Poll ───────────────────────────────────────────────────────────────────────
@app.post("/poll")
async def poll(body: dict):
    api_key = body.get("api_key", "")
    job_id  = body.get("job_id", "")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(
            f"{API_BASE}/v2/transcript/{job_id}",
            headers={"Authorization": api_key},
        )
    if r.status_code != 200:
        raise HTTPException(status_code=r.status_code, detail=r.text)
    return r.json()
