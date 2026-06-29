from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uuid
import os
import shutil
import sqlite3

# Import components
from db import init_db, get_db_connection
from task_queue import start_worker
from agent_engine import AgentOrchestrator
from voice_pipeline import transcribe_audio, synthesize_speech

app = FastAPI(title="Sovereign Voice & Agentic Workflow Platform")

# CORS middleware for local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Database and Background Worker Queue
@app.on_event("startup")
def startup_event():
    init_db()
    start_worker()

# Ensure directories exist
os.makedirs(os.path.join("frontend", "static", "audio"), exist_ok=True)
os.makedirs("uploads", exist_ok=True)

class ChatRequest(BaseModel):
    session_id: str
    message: str
    voice_response: bool = True

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    try:
        session_id = req.session_id or str(uuid.uuid4())
        orchestrator = AgentOrchestrator(session_id)
        
        # Run agent engine loop
        result = orchestrator.process_input(req.message)
        
        # Synthesize audio if requested
        audio_url = ""
        if req.voice_response:
            audio_filename = f"{uuid.uuid4()}.mp3"
            # Auto-detect speech language for synth
            lang = "en"
            if "hindi" in req.message.lower() or "अनुवाद" in req.message:
                lang = "hi"
            elif "telugu" in req.message.lower() or "అనువ" in req.message:
                lang = "te"
            elif "tamil" in req.message.lower() or "மொழி" in req.message:
                lang = "ta"
            
            audio_url = synthesize_speech(result["response"], audio_filename, lang=lang)
            
        return {
            "session_id": session_id,
            "response": result["response"],
            "reasoning_steps": result["reasoning_steps"],
            "audio_url": audio_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/process")
async def process_voice_endpoint(
    session_id: str = Form(...),
    text_hint: str = Form(None),
    file: UploadFile = File(...)
):
    try:
        temp_file_path = f"uploads/{uuid.uuid4()}_{file.filename}"
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Transcribe audio (using text_hint fallback if empty audio)
        transcribed_text = text_hint or transcribe_audio(temp_file_path)
        
        # Run agent loop
        orchestrator = AgentOrchestrator(session_id)
        result = orchestrator.process_input(transcribed_text)
        
        # Synthesize audio response
        audio_filename = f"{uuid.uuid4()}.mp3"
        audio_url = synthesize_speech(result["response"], audio_filename)
        
        # Clean up upload file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            
        return {
            "session_id": session_id,
            "transcribed_text": transcribed_text,
            "response": result["response"],
            "reasoning_steps": result["reasoning_steps"],
            "audio_url": audio_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/queue/status")
async def queue_status():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, task_type, status, payload, result, created_at FROM background_jobs ORDER BY created_at DESC LIMIT 10")
        jobs = []
        for row in cursor.fetchall():
            jobs.append({
                "id": row[0],
                "task_type": row[1],
                "status": row[2],
                "payload": json.loads(row[3]) if row[3] else {},
                "result": json.loads(row[4]) if row[4] else {},
                "created_at": row[5]
            })
        conn.close()
        return {"jobs": jobs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/metrics")
async def system_metrics_endpoint():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT metric_name, metric_value, recorded_at FROM system_metrics ORDER BY recorded_at DESC")
        metrics = [{"metric_name": r[0], "metric_value": r[1], "recorded_at": r[2]} for r in cursor.fetchall()]
        conn.close()
        return {"metrics": metrics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Mount static and frontend files
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
