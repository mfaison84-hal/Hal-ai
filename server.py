from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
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
app.mount('/',StaticFiles(directory=Path(__file__).parent/'web',html=True),name='web')
