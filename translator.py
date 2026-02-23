import requests # type: ignore
import concurrent.futures
import time

OLLAMA_API_URL = "http://127.0.0.1:11434/api/generate"

SYSTEM_PROMPT = """You are a professional subtitle translator.
Translate the following text into natural, fluent Chinese (Simplified).
Do NOT include any explanations, transliterations, or original text in your output.
Just provide the pure Chinese translation. If the text is already in Chinese, just output it as is."""

def translate_text(text: str, model: str) -> str:
    """
    Sends a single text string to Ollama for translation.
    """
    payload = {
        "model": model,
        "prompt": text,
        "system": SYSTEM_PROMPT,
        "stream": False,
        "options": {
            "temperature": 0.0,
            "top_p": 0.1
        }
    }
    
    try:
        # Using proxies={"http": None, "https": None} to bypass system proxies (e.g. VPNs)
        resp = requests.post(
            OLLAMA_API_URL, 
            json=payload, 
            timeout=10.0,
            proxies={"http": None, "https": None}
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as e:
        print(f"[Translator Error] Failed to translate '{text}': {e}")
        return text # Fallback to original text if translation fails

def process_block(args):
    """
    Worker function to translate a single SRT block.
    """
    block, model, output_format = args
    original_text = block["text"]
    if not original_text:
        return block
        
    start_t = time.time()
    zh_text = translate_text(original_text, model)
    
    if output_format == "bilingual":
        # Merge translations: Chinese on top, original on bottom
        block["text"] = f"{zh_text}\n{original_text}"
    else:
        # Pure Chinese
        block["text"] = zh_text
    
    print(f"[Translator] '{original_text}' -> '{zh_text}' ({time.time() - start_t:.2f}s)")
    return block

def translate_srt_blocks(srt_blocks, model="qwen2.5:3b", output_format="bilingual", max_workers=3):
    """
    Takes a list of SRT blocks and translates their 'text' fields concurrently.
    """
    print(f"[Translator] Starting translation logic with {max_workers} concurrent workers (Model: {model})...")
    start_time = time.time()
    
    args_list = [(b, model, output_format) for b in srt_blocks]
    
    # Use ThreadPoolExecutor for concurrent API requests to Ollama
    # Order matters for SRT, so we use map to preserve the order
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        translated_blocks = list(executor.map(process_block, args_list))
        
    print(f"[Translator] Translation of {len(srt_blocks)} blocks completed. ({time.time() - start_time:.2f}s)")
    return translated_blocks
