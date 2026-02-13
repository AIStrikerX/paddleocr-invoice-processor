"""
Setup script to ensure PaddleOCR repo is available.
This runs before the Streamlit app starts.
"""
import os
import subprocess
import sys
from pathlib import Path


def setup_paddleocr_repo():
    """Clone PaddleOCR repository if it doesn't exist"""
    repo_path = Path("PaddleOCR_repo")
    
    if repo_path.exists() and (repo_path / "ppocr").exists():
        print("✅ PaddleOCR repository already exists")
        return True
    
    print("📦 PaddleOCR repository not found. Cloning...")
    try:
        # Clone the repository
        subprocess.run(
            ["git", "clone", "--depth=1", 
             "https://github.com/PaddlePaddle/PaddleOCR.git", 
             "PaddleOCR_repo"],
            check=True,
            capture_output=True,
            text=True
        )
        print("✅ PaddleOCR repository cloned successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to clone PaddleOCR repository: {e}")
        print(f"STDOUT: {e.stdout}")
        print(f"STDERR: {e.stderr}")
        return False
    except FileNotFoundError:
        print("❌ Git not found. Please install git or include PaddleOCR_repo in your deployment")
        return False


if __name__ == "__main__":
    success = setup_paddleocr_repo()
    sys.exit(0 if success else 1)
