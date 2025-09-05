from fastapi import FastAPI, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from gtts import gTTS
from googletrans import Translator
from cryptography.fernet import Fernet
import logging
import os
import tempfile

app = FastAPI()

# Configure Logging
logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Encryption Key for Audio (read from environment variable)
encryption_key = os.getenv("FERNET_KEY")

if not encryption_key:
    raise ValueError("FERNET_KEY environment variable is not set!")

cipher = Fernet(encryption_key.encode())


# Directory to store audio files
AUDIO_DIR = "audio_files"
os.makedirs(AUDIO_DIR, exist_ok=True)

# Language Mapping
LANGUAGE_MAPPING = {
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "zh": "Chinese",
    "ar": "Arabic",
    "hi": "Hindi",
    "it": "Italian",
    "pt": "Portuguese",
    "ru": "Russian",
    "ja": "Japanese",
    "ko": "Korean",
    "tr": "Turkish"
}

@app.post("/translate/")
async def translate_and_speak(
    text: str = Form(...),
    input_lang_code: str = Form(...),
    output_lang_code: str = Form(...)
):
    try:
        # Translate Text
        translator = Translator()
        translated_text = translator.translate(text, src=input_lang_code, dest=output_lang_code).text

        # Generate Audio
        tts = gTTS(translated_text, lang=output_lang_code)
        filename = next(tempfile._get_candidate_names()) + ".mp3"
        file_path = os.path.join(AUDIO_DIR, filename)
        tts.save(file_path)

        # Encrypt the file
        with open(file_path, "rb") as file:
            encrypted_data = cipher.encrypt(file.read())
        with open(file_path, "wb") as file:
            file.write(encrypted_data)

        return JSONResponse({
            "original_text": text,
            "translated_text": translated_text,
            "audio_file": filename
        })

    except Exception as e:
        logging.error(f"Error during translation: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/audio/{filename}")
async def serve_audio(filename: str):
    try:
        file_path = os.path.join(AUDIO_DIR, filename)
        decrypted_path = os.path.join(AUDIO_DIR, f"decrypted_{filename}")

        # Decrypt and save temp decrypted file
        with open(file_path, "rb") as file:
            encrypted_data = file.read()
        with open(decrypted_path, "wb") as file:
            file.write(cipher.decrypt(encrypted_data))

        return FileResponse(decrypted_path, media_type="audio/mp3")
    except Exception as e:
        logging.error(f"Error decrypting audio: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


# Serve frontend
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
