import os
import logging
from gtts import gTTS

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Ensure audio storage folder exists
AUDIO_DIR = os.path.join("frontend", "static", "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

def transcribe_audio(audio_file_path: str) -> str:
    """Mock Speech to Text (STT) parsing the audio input.
    In a real Sarvam deployment, this sends audio bytes to the Samvaad STT API.
    """
    logging.info(f"Transcribing audio file: {audio_file_path}")
    # Simulating STT transcription output
    # Usually we get audio from the UI which has a text hint or we return a standard practice prompt
    return "Show all product inventory"

def synthesize_speech(text: str, filename: str, lang: str = "en") -> str:
    """Synthesizes text into speech MP3 file using gTTS.
    In a real Sarvam deployment, this uses Sarvam TTS API.
    """
    logging.info(f"Synthesizing text: '{text[:30]}' in language '{lang}'")
    try:
        # Map languages standard codes if needed
        lang_code = "en"
        if lang.lower() in ["hi", "hindi"]:
            lang_code = "hi"
        elif lang.lower() in ["te", "telugu"]:
            lang_code = "te"
        elif lang.lower() in ["ta", "tamil"]:
            lang_code = "ta"
            
        clean_text = text
        # Remove markdown chars for speech readability
        for char in ["*", "_", "#", "`", "[", "]"]:
            clean_text = clean_text.replace(char, "")
            
        tts = gTTS(text=clean_text[:200], lang=lang_code)
        dest_path = os.path.join(AUDIO_DIR, filename)
        tts.save(dest_path)
        logging.info(f"Audio file saved to: {dest_path}")
        return f"/static/audio/{filename}"
    except Exception as e:
        logging.error(f"Speech synthesis error: {e}")
        return ""
