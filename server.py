from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os, json, urllib.request
from pydantic import BaseModel, Field
from pathlib import Path
import base64, io, threading
import numpy as np
import soundfile as sf
from kokoro import KPipeline
app=FastAPI(); lock=threading.Lock(); pipeline=None
VOICES=['af_heart','af_bella','af_nicole','af_sarah','af_sky','am_adam','am_michael']
class Request(BaseModel):
    text: str=Field(min_length=1,max_length=2000)
    voice: str='af_heart'
    speed: float=Field(default=1,ge=.65,le=1.35)
@app.post('/api/speech')
def speech(req:Request):
    global pipeline
    if req.voice not in VOICES: raise HTTPException(400,'Unknown voice')
    with lock:
        if pipeline is None: pipeline=KPipeline(lang_code='a')
        chunks=[]; segments=[]; offset=0
        for _,phonemes,audio in pipeline(req.text,voice=req.voice,speed=req.speed):
            a=np.asarray(audio,dtype=np.float32); duration=len(a)/24000
            chunks.append(a); segments.append(dict(start=offset,duration=duration,phonemes=phonemes)); offset+=duration
        if not chunks: raise HTTPException(422,'No speech generated')
        buf=io.BytesIO(); sf.write(buf,np.concatenate(chunks),24000,format='WAV')
    return dict(audio=base64.b64encode(buf.getvalue()).decode(),segments=segments)
ROOT=Path(__file__).parent
@app.get('/')
def home():
    return FileResponse(ROOT/'index.html',headers={'Cache-Control':'no-cache'})
@app.get('/mike.vrm')
def mike():
    return FileResponse(ROOT/'mike.vrm',media_type='model/gltf-binary')
class ChatRequest(BaseModel):
    messages: list[dict[str,str]]
@app.post('/api/chat')
def chat(req:ChatRequest):
    endpoint=os.getenv('HAL_CHAT_URL')
    if not endpoint: raise HTTPException(503,'No AI provider configured')
    messages=[{'role':'system','content':'You are HAL, a friendly conversational assistant. Reply naturally and concisely for spoken conversation.'}]
    messages.extend(m for m in req.messages[-12:] if m.get('role') in ('user','assistant') and len(m.get('content',''))<=4000)
    data=json.dumps({'model':os.getenv('HAL_CHAT_MODEL','local-model'),'messages':messages,'max_tokens':250}).encode()
    headers={'Content-Type':'application/json'}
    if os.getenv('HAL_CHAT_KEY'): headers['Authorization']='Bearer '+os.environ['HAL_CHAT_KEY']
    try:
        with urllib.request.urlopen(urllib.request.Request(endpoint,data=data,headers=headers),timeout=45) as r:
            return {'reply':json.load(r)['choices'][0]['message']['content']}
    except Exception: raise HTTPException(502,'AI provider unavailable')
if (ROOT/'web').is_dir(): app.mount('/',StaticFiles(directory=ROOT/'web',html=True),name='web')
