import sqlite3
import json
import time
import threading
import logging

DB_PATH = "platform.db"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def start_worker():
    worker_thread = threading.Thread(target=_worker_loop, daemon=True)
    worker_thread.start()
    logging.info("Background job queue worker started.")

def _worker_loop():
    while True:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            # Fetch one pending job
            cursor.execute(
                "SELECT id, task_type, payload FROM background_jobs WHERE status = 'pending' LIMIT 1"
            )
            row = cursor.fetchone()
            
            if row:
                job_id, task_type, payload_str = row
                logging.info(f"Processing job {job_id} of type {task_type}")
                
                # Mark as processing
                cursor.execute(
                    "UPDATE background_jobs SET status = 'processing', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (job_id,)
                )
                conn.commit()
                
                # Execute the job logic
                result = None
                success = True
                try:
                    payload = json.loads(payload_str)
                    result = _execute_task(task_type, payload)
                except Exception as ex:
                    logging.error(f"Task error: {ex}")
                    result = {"error": str(ex)}
                    success = False
                
                status = "completed" if success else "failed"
                cursor.execute(
                    "UPDATE background_jobs SET status = ?, result = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (status, json.dumps(result), job_id)
                )
                conn.commit()
                
            conn.close()
        except Exception as e:
            logging.error(f"Queue worker iteration error: {e}")
            
        time.sleep(2)  # Poll database queue every 2 seconds

def _execute_task(task_type, payload):
    # Simulate high-intensity dubbing or translation workflows
    if task_type == "dubbing":
        source_text = payload.get("source_text", "")
        target_lang = payload.get("target_lang", "Hindi")
        
        logging.info(f"Dubbing script to {target_lang}: {source_text[:30]}...")
        # Simulate translation and speech synthesis delays (5 seconds)
        time.sleep(5)
        
        translated_text = f"[Translated to {target_lang}]: {source_text[::-1][:50]}" # Simple mocked translation reverse
        if target_lang.lower() == "hindi":
            translated_text = f"अनुवादित स्क्रिप्ट: {source_text[:20]}..."
        elif target_lang.lower() == "telugu":
            translated_text = f"అనువదించబడిన స్క్రిప్ట్: {source_text[:20]}..."
            
        return {
            "status": "success",
            "source_length": len(source_text),
            "target_language": target_lang,
            "translated_script": translated_text,
            "synthesized_audio_url": f"/static/audio/jobs/{time.time()}_dubbed.mp3"
        }
    else:
        raise ValueError(f"Unknown task type: {task_type}")
