import speech_recognition as sr
import os
import uuid
import logging
import subprocess
import wave
import contextlib

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Temp directory for audio conversions
TEMP_DIR = "temp_audio"
os.makedirs(TEMP_DIR, exist_ok=True)


def transcribe_audio(file_path):
    """
    Convert audio file to text using Google Speech Recognition.
    Handles multiple audio formats with multiple fallback methods.
    """
    logger.info(f"Transcribing audio file: {file_path}")

    # ── Guard: file must exist ──
    if not file_path or not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        return "Audio file not found."

    # ── Guard: file must not be empty ──
    file_size = os.path.getsize(file_path)
    if file_size == 0:
        logger.error("Empty audio file received.")
        return "Audio file is empty. Please try recording again."

    logger.info(f"File size: {file_size} bytes | Path: {file_path}")

    # ── Text file (from text mode) ──
    if file_path.endswith('.txt'):
        return read_text_file(file_path)

    # ── Audio file — try multiple methods ──
    return transcribe_audio_multiformat(file_path)


# ─────────────────────────────────────────────
# TEXT FILE READER
# ─────────────────────────────────────────────

def read_text_file(file_path):
    """Read plain text file — used when candidate answered in text mode"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read().strip()
        if text:
            logger.info(f"Text file read successfully: {text[:60]}...")
            return text
        else:
            logger.warning("Text file is empty.")
            return "Empty text received. Please type your answer."
    except Exception as e:
        logger.error(f"Error reading text file: {e}")
        return "Could not read text file. Please try again."


# ─────────────────────────────────────────────
# AUDIO TRANSCRIPTION — MULTI FORMAT
# ─────────────────────────────────────────────

def transcribe_audio_multiformat(file_path):
    """
    Try multiple transcription methods in order:
    1. Direct WAV transcription
    2. FFmpeg conversion → WAV → transcription
    3. Friendly fallback message
    """

    # Method 1: Direct (best for WAV files)
    result = transcribe_direct(file_path)
    if is_valid_transcription(result):
        logger.info("✅ Direct transcription succeeded.")
        return result

    # Method 2: FFmpeg conversion
    result = transcribe_with_ffmpeg(file_path)
    if is_valid_transcription(result):
        logger.info("✅ FFmpeg transcription succeeded.")
        return result

    # Method 3: Friendly failure message
    logger.warning("❌ All transcription methods failed.")
    return "Audio could not be processed. Please use text mode or ensure you are speaking clearly."


def is_valid_transcription(result):
    """Check if transcription result is usable"""
    if not result:
        return False
    failure_indicators = [
        "could not understand", "failed", "not found",
        "empty", "error", "could not be processed"
    ]
    result_lower = result.lower()
    return not any(indicator in result_lower for indicator in failure_indicators)


# ─────────────────────────────────────────────
# METHOD 1: DIRECT TRANSCRIPTION
# ─────────────────────────────────────────────

def transcribe_direct(file_path):
    """
    Direct speech recognition — works best with clean WAV files.
    Uses Google Speech Recognition API.
    """
    recognizer = sr.Recognizer()

    try:
        with sr.AudioFile(file_path) as source:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.record(source)

        text = recognizer.recognize_google(audio)
        logger.info(f"Direct transcription: '{text[:60]}...'")
        return text

    except sr.UnknownValueError:
        logger.warning("Direct: Could not understand audio.")
        return None
    except sr.RequestError as e:
        logger.error(f"Direct: Google Speech API error — {e}")
        return None
    except Exception as e:
        logger.error(f"Direct: Unexpected error — {e}")
        return None


# ─────────────────────────────────────────────
# METHOD 2: FFMPEG CONVERSION + TRANSCRIPTION
# ─────────────────────────────────────────────

def transcribe_with_ffmpeg(file_path):
    """
    Convert audio to WAV using FFmpeg, then transcribe.
    Handles MP3, WebM, OGG, M4A, and other formats.
    """
    recognizer = sr.Recognizer()
    wav_path = os.path.join(TEMP_DIR, f"{uuid.uuid4()}.wav")

    try:
        # ── Check FFmpeg availability ──
        if not is_ffmpeg_available():
            logger.warning("FFmpeg not installed. Skipping conversion.")
            return None

        # ── Convert to WAV ──
        logger.info(f"Converting {file_path} → WAV via FFmpeg")
        success = convert_to_wav(file_path, wav_path)
        if not success:
            return None

        # ── Validate converted file ──
        if not os.path.exists(wav_path) or os.path.getsize(wav_path) == 0:
            logger.error("Converted WAV file is empty or missing.")
            return None

        # ── Transcribe converted WAV ──
        with sr.AudioFile(wav_path) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.record(source)

        text = recognizer.recognize_google(audio)
        logger.info(f"FFmpeg transcription: '{text[:60]}...'")
        return text

    except sr.UnknownValueError:
        logger.warning("FFmpeg: Could not understand audio after conversion.")
        return None
    except sr.RequestError as e:
        logger.error(f"FFmpeg: Google Speech API error — {e}")
        return None
    except Exception as e:
        logger.error(f"FFmpeg: Unexpected error — {e}")
        return None
    finally:
        # ── Always clean up temp file ──
        cleanup_temp_file(wav_path)


def is_ffmpeg_available():
    """Check if FFmpeg is installed on the system"""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def convert_to_wav(input_path, output_path):
    """
    Convert any audio format to WAV using FFmpeg.
    Returns True if successful, False otherwise.
    """
    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",                    # Overwrite output file if exists
                "-i", input_path,        # Input file
                "-acodec", "pcm_s16le",  # WAV codec
                "-ac", "1",              # Mono channel
                "-ar", "16000",          # 16kHz sample rate (optimal for speech)
                "-f", "wav",             # Force WAV format
                output_path
            ],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logger.error(f"FFmpeg conversion failed:\n{result.stderr}")
            return False

        logger.info(f"FFmpeg conversion successful → {output_path}")
        return True

    except Exception as e:
        logger.error(f"FFmpeg convert_to_wav error: {e}")
        return False


def cleanup_temp_file(file_path):
    """Safely delete a temporary file"""
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Cleaned up temp file: {file_path}")
    except Exception as e:
        logger.warning(f"Could not delete temp file {file_path}: {e}")


# ─────────────────────────────────────────────
# UTILITY
# ─────────────────────────────────────────────

def get_audio_duration(file_path):
    """
    Get duration of a WAV file in seconds.
    Returns None if file is not a valid WAV.
    """
    try:
        with contextlib.closing(wave.open(file_path, 'r')) as f:
            frames = f.getnframes()
            rate = f.getframerate()
            duration = frames / float(rate)
            logger.info(f"Audio duration: {duration:.2f} seconds")
            return duration
    except Exception as e:
        logger.warning(f"Could not read audio duration: {e}")
        return None


def is_audio_too_short(file_path, min_seconds=1.0):
    """
    Check if audio is too short to contain a meaningful answer.
    Returns True if too short, False otherwise.
    """
    duration = get_audio_duration(file_path)
    if duration is None:
        return False  # Can't determine — let it proceed
    if duration < min_seconds:
        logger.warning(f"Audio too short: {duration:.2f}s (minimum: {min_seconds}s)")
        return True
    return False