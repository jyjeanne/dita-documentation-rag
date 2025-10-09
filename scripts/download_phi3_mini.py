"""
Download Phi-3 Mini GGUF model for low-spec systems
Size: ~2.3GB (Q4_K_M quantization)
"""
import os
import urllib.request
from pathlib import Path
from tqdm import tqdm

# Model details
MODEL_URL = "https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf"
MODEL_NAME = "Phi-3-mini-4k-instruct-q4.gguf"

# Get project root and models directory
project_root = Path(__file__).parent.parent
models_dir = project_root / "models"
models_dir.mkdir(exist_ok=True)

model_path = models_dir / MODEL_NAME

class DownloadProgressBar(tqdm):
    def update_to(self, b=1, bsize=1, tsize=None):
        if tsize is not None:
            self.total = tsize
        self.update(b * bsize - self.n)

def download_model():
    if model_path.exists():
        print(f"✓ Model already exists at: {model_path}")
        print(f"  Size: {model_path.stat().st_size / (1024**3):.2f} GB")
        return

    print(f"Downloading Phi-3 Mini model (~2.3GB)...")
    print(f"URL: {MODEL_URL}")
    print(f"Destination: {model_path}")
    print("\nThis may take 10-30 minutes depending on your internet speed...\n")

    with DownloadProgressBar(unit='B', unit_scale=True, miniters=1, desc=MODEL_NAME) as t:
        urllib.request.urlretrieve(MODEL_URL, model_path, reporthook=t.update_to)

    print(f"\n✓ Download complete!")
    print(f"  Model saved to: {model_path}")
    print(f"  Size: {model_path.stat().st_size / (1024**3):.2f} GB")

if __name__ == "__main__":
    try:
        download_model()
        print("\n✅ Ready to use! Run: uv run python app.py")
    except KeyboardInterrupt:
        print("\n\n❌ Download cancelled")
        if model_path.exists():
            model_path.unlink()
    except Exception as e:
        print(f"\n❌ Error downloading model: {e}")
        print("\nAlternative: Download manually from:")
        print(f"  {MODEL_URL}")
        print(f"\nSave to: {model_path}")
