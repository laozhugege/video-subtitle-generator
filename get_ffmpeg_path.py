import sys
import os
import subprocess

def get_ffmpeg_binary_path():
    try:
        # Try to use 'which ffmpeg' to get the reliable global path
        result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    # Common macOS paths (Homebrew Intel/ARM and MacPorts)
    common_paths = [
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
        "/opt/local/bin/ffmpeg",
        "/usr/bin/ffmpeg"
    ]
    for p in common_paths:
        if os.path.exists(p) and os.access(p, os.X_OK):
            return p
    return "ffmpeg"
print(get_ffmpeg_binary_path())
