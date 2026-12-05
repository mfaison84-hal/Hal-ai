import os, sqlite3, json, secrets
import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(title="HAL Conversational Engine")
DB = os.getenv("HAL_DB", "hal.sqlite")
MODEL = os.getenv("HAL_MODEL", "qwen2.5:3b")
URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
SYSTEM = "You are HAL, a warm, witty conversational assistant. Speak naturally, remember relevant context, and be truthful about uncertainty. Keep spoken answers concise."
def connect():
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, session TEXT, role TEXT, content TEXT)")
    return db

class Chat(BaseModel):
    session: str = Field(min_length=16, max_length=128)
    message: str = Field(min_length=1, max_length=12000)

@app.get("/health")
async def health():
    return {"service": "HAL", "model": MODEL}

@app.post("/chat")
async def chat(body: Chat, authorization: str = Header(default="")):
    key = os.getenv("HAL_API_KEY")
    if not key or not secrets.compare_digest(authorization, "Bearer " + key):
        raise HTTPException(401, "Unauthorized")
    with connect() as db:
        rows = db.execute("SELECT role, content FROM messages WHERE session=? ORDER BY id DESC LIMIT 24", (body.session,)).fetchall()
    messages = [{"role":"system","content":SYSTEM}] + [{"role":r,"content":c} for r,c in reversed(rows)] + [{"role":"user","content":body.message}]
    async def stream():
        parts = []
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                async with client.stream("POST", URL + "/api/chat", json={"model":MODEL,"messages":messages,"stream":True}) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line: continue
                        data = json.loads(line)
                        if data.get("error"): raise RuntimeError("Model error")
                        token = data.get("message", {}).get("content", "")
                        if token:
                            parts.append(token)
                            yield json.dumps({"token":token}) + "\n"
                        if data.get("done"):
                            with connect() as db:
                                db.executemany("INSERT INTO messages(session,role,content) VALUES(?,?,?)", [(body.session,"user",body.message),(body.session,"assistant","".join(parts))])
                            yield json.dumps({"done":True}) + "\n"
                            return
        except (httpx.HTTPError, ValueError, RuntimeError):
            yield json.dumps({"error":"Model unavailable"}) + "\n"
    return StreamingResponse(stream(), media_type="application/x-ndjson")
