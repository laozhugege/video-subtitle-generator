import os
import ffmpeg # type: ignore
import tempfile
import time
import subprocess
from faster_whisper import WhisperModel # type: ignore
from translator import translate_srt_blocks

def get_ffmpeg_path() -> str:
    """
    GUI Apps on macOS don't inherit the terminal's $PATH. 
    This function searches common installation directories for ffmpeg.
    """
    try:
        # If launched from terminal, 'which' might work
        result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True, check=True)
        path = result.stdout.strip()
        if path: return path
    except:
        pass
        
    common_paths = [
        "/opt/homebrew/bin/ffmpeg",    # Apple Silicon Homebrew
        "/usr/local/bin/ffmpeg",       # Intel Homebrew
        "/opt/local/bin/ffmpeg",       # MacPorts
        "/usr/bin/ffmpeg",
        # Optionally, check the current directory if we bundled it:
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "ffmpeg")
    ]
    for p in common_paths:
        if os.path.exists(p) and os.access(p, os.X_OK):
            return p
            
    # Fallback to just the string "ffmpeg" and hope it's on PATH
    return "ffmpeg"

def extract_audio(video_path: str, output_audio_path: str):
    """
    Extracts audio from a video file and saves it as a 16kHz mono WAV file
    suitable for Whisper processing.
    """
    print(f"[Engine] Extracting audio from {os.path.basename(video_path)}...")
    start_time = time.time()
    
    ffmpeg_executable = get_ffmpeg_path()
    print(f"[Engine] Using FFmpeg executable at: {ffmpeg_executable}")
    
    try:
        (
            ffmpeg
            .input(video_path)
            .output(output_audio_path, ac=1, ar="16000", vn=None)
            .overwrite_output()
            .run(cmd=ffmpeg_executable, quiet=True)
        )
        print(f"[Engine] Audio extraction complete. ({time.time() - start_time:.2f}s)")
        return True
    except ffmpeg.Error as e:
        print(f"[Engine Error] FFmpeg failed: {e.stderr.decode() if e.stderr else e}")
        return False

def format_timestamp(seconds: float) -> str:
    """
    Convert seconds to SRT time format: HH:MM:SS,mmm
    """
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def transcribe_audio(audio_path: str, model_size="small"):
    """
    Loads faster-whisper and transcribes the audio file.
    Returns a list of dictionaries with start/end strings and text.
    It automatically detects the language and returns the language code.
    """
    print(f"[Engine] Loading Whisper model '{model_size}'...")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    
    print("[Engine] Starting transcription (auto-detecting language)...")
    start_time = time.time()
    
    # language is intentionally omitted so faster-whisper auto-detects
    segments_gen, info = model.transcribe(audio_path, beam_size=5)
    
    detected_lang = info.language
    print(f"[Engine] Detected language: {detected_lang} (Probability: {info.language_probability:.2f})")
    
    srt_blocks = []
    # Force iteration to compute all segments
    for idx, segment in enumerate(segments_gen, start=1):
        block = {
            "index": idx,
            "start": format_timestamp(segment.start),
            "end": format_timestamp(segment.end),
            "text": segment.text.strip()
        }
        srt_blocks.append(block)
        print(f"[{block['start']} -> {block['end']}] {block['text']}")
        
    print(f"[Engine] Transcription completed. ({time.time() - start_time:.2f}s)")
    return srt_blocks, detected_lang

def generate_srt_file(srt_blocks, output_srt_path):
    """
    Saves the list of blocks to an SRT file.
    """
    with open(output_srt_path, "w", encoding="utf-8") as f:
        for b in srt_blocks:
            f.write(f"{b['index']}\n")
            f.write(f"{b['start']} --> {b['end']}\n")
            f.write(f"{b['text']}\n\n")
    print(f"[Engine] Successfully saved SRT to {output_srt_path}")

def process_video_to_srt(video_path: str):
    """
    End-to-end Phase 1 runner.
    """
    if not os.path.exists(video_path):
        print("[Engine Error] Video file not found.")
        return

    base_name = os.path.splitext(video_path)[0]
    temp_audio_path = f"{base_name}_temp_audio.wav"
    output_srt_path = f"{base_name}.srt"

    if extract_audio(video_path, temp_audio_path):
        blocks, lang = transcribe_audio(temp_audio_path)
        print(f"[Engine] Starting translation pipeline for {len(blocks)} blocks...")
        bilingual_blocks = translate_srt_blocks(blocks)
        generate_srt_file(bilingual_blocks, output_srt_path)
        
        # Cleanup
        if os.path.exists(temp_audio_path):
            os.remove(temp_audio_path)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        process_video_to_srt(sys.argv[1])
    else:
        print("Usage: python core.py <path_to_video_file>")
