# 🚀 PaddleOCR Deployment Guide

This guide covers deploying your PaddleOCR invoice processing application to various cloud platforms.

---

## 📋 Deployment Options

### Option 1: Streamlit Community Cloud (Recommended for Testing) ⭐

**Pros:**
- Free tier available
- Easy deployment (GitHub integration)
- Good for demos/prototypes

**Cons:**
- Limited resources (1GB RAM on free tier)
- Model files need to be downloaded on first run
- May be slow for large documents

#### Steps:

1. **Prepare Your Repository:**
   ```bash
   # Initialize git if not already done
   git init
   git add .
   git commit -m "Initial commit for deployment"
   
   # Push to GitHub
   git remote add origin https://github.com/YOUR_USERNAME/paddleocr-app.git
   git push -u origin main
   ```

2. **Create `.streamlit/secrets.toml` (if needed):**
   ```toml
   # Add any API keys or secrets here
   # This file is NOT committed to git
   ```

3. **Deploy to Streamlit Cloud:**
   - Go to https://share.streamlit.io/
   - Sign in with GitHub
   - Click "New app"
   - Select your repository
   - Set main file: `streamlit_app.py`
   - Click "Deploy"

4. **Important Notes:**
   - First launch will be slow (downloading models ~1GB)
   - Consider hosting models externally (S3/GCS) and downloading on startup
   - Free tier has 1GB RAM limit - may need paid plan

---

### Option 2: Hugging Face Spaces (Best for ML Apps) 🤗

**Pros:**
- Free GPU available (optional)
- Better suited for ML models
- Persistent storage
- Good performance

**Cons:**
- Slightly more complex setup
- Public by default (can make private with subscription)

#### Steps:

1. **Create Space:**
   - Go to https://huggingface.co/spaces
   - Click "Create new Space"
   - Choose "Streamlit" as SDK
   - Name your space

2. **Add Files:**
   ```bash
   git clone https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE
   cd YOUR_SPACE
   
   # Copy your files
   cp -r /path/to/paddleocr/* .
   
   # Create README.md for Space
   cat > README.md << 'EOF'
   ---
   title: PaddleOCR Invoice Processor
   emoji: 📄
   colorFrom: blue
   colorTo: green
   sdk: streamlit
   sdk_version: "1.28.0"
   app_file: streamlit_app.py
   pinned: false
   ---
   
   # PaddleOCR Invoice Processing
   
   Multilingual OCR and invoice processing powered by PaddleOCR.
   EOF
   
   git add .
   git commit -m "Deploy PaddleOCR app"
   git push
   ```

3. **Enable GPU (Optional):**
   - In Space settings, select "T4 small" GPU
   - Costs ~$0.60/hour (only when running)

---

### Option 3: Docker + Self-Hosting (Production) 🐳

**Best for:** Full control, production deployments

#### Create Dockerfile:

```dockerfile
FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create output directories
RUN mkdir -p ocr_structure_results ocr_text_output

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

# Run Streamlit
CMD ["streamlit", "run", "streamlit_app.py", "--server.address", "0.0.0.0"]
```

#### docker-compose.yml:

```yaml
version: '3.8'

services:
  paddleocr:
    build: .
    ports:
      - "8501:8501"
    volumes:
      - ./inference_models:/app/inference_models
      - ./images:/app/images
      - ./ocr_structure_results:/app/ocr_structure_results
      - ./ocr_text_output:/app/ocr_text_output
    environment:
      - STREAMLIT_SERVER_HEADLESS=true
      - STREAMLIT_SERVER_PORT=8501
    restart: unless-stopped
```

#### Deploy:

```bash
# Build and run
docker-compose up -d

# Access at http://localhost:8501
```

**Deploy to Cloud:**
- **Railway:** `railway up` (auto-detects Dockerfile)
- **Render:** Connect GitHub repo, set Dockerfile
- **DigitalOcean App Platform:** Deploy from GitHub
- **AWS ECS/Fargate:** Use ECR + ECS service

---

### Option 4: Railway.app (Quick & Easy) 🚂

**Pros:**
- Simple deployment
- Free tier available ($5/month credit)
- Auto-scaling

#### Steps:

1. **Install Railway CLI:**
   ```bash
   npm install -g @railway/cli
   railway login
   ```

2. **Deploy:**
   ```bash
   railway init
   railway up
   ```

3. **Configure:**
   - Set build command: `pip install -r requirements.txt`
   - Set start command: `streamlit run streamlit_app.py --server.address 0.0.0.0`
   - Add custom domain (optional)

---

### Option 5: Render.com (Alternative to Heroku)

1. Create `render.yaml`:

```yaml
services:
  - type: web
    name: paddleocr-app
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port $PORT
    envVars:
      - key: PYTHON_VERSION
        value: 3.10.0
```

2. Push to GitHub and connect to Render

---

## 🗂️ Model Files Handling

Your `inference_models/` folder is ~1GB. Options:

### Option A: Include in Git (Simple but slow)
```bash
git lfs install
git lfs track "inference_models/**"
git add .gitattributes
```

### Option B: Download on First Run (Recommended)

Add to `streamlit_app.py`:

```python
import os
from pathlib import Path
import urllib.request
import tarfile

def download_models():
    """Download PaddleOCR models if not present"""
    models_dir = Path("inference_models")
    
    if models_dir.exists() and any(models_dir.iterdir()):
        return  # Models already exist
    
    st.info("⏳ Downloading OCR models (first run only, ~1GB)...")
    models_dir.mkdir(exist_ok=True)
    
    # Model URLs - update with your model sources
    models = {
        "en_PP-OCRv3_det_infer": "https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_det_infer.tar",
        "en_PP-OCRv3_rec_infer": "https://paddleocr.bj.bcebos.com/PP-OCRv3/english/en_PP-OCRv3_rec_infer.tar",
        # Add other models...
    }
    
    for name, url in models.items():
        tar_path = models_dir / f"{name}.tar"
        if not (models_dir / name).exists():
            urllib.request.urlretrieve(url, tar_path)
            with tarfile.open(tar_path) as tar:
                tar.extractall(models_dir)
            tar_path.unlink()  # Delete tar file
    
    st.success("✅ Models downloaded successfully!")

# Call at app startup
download_models()
```

### Option C: External Storage (Production)

Upload to S3/GCS/Azure Blob and download on startup:

```python
import boto3

def download_from_s3():
    s3 = boto3.client('s3')
    s3.download_file('your-bucket', 'models/model.tar', 'local/path/model.tar')
```

---

## 🧪 Testing Before Deployment

### Local Testing:

```bash
# Test Streamlit locally
streamlit run streamlit_app.py

# Test with production settings
streamlit run streamlit_app.py --server.headless true

# Test Docker build
docker build -t paddleocr-app .
docker run -p 8501:8501 paddleocr-app
```

### Performance Optimization:

1. **Enable Caching:**
   ```python
   @st.cache_resource
   def load_ocr_model():
       return InvoiceOCR(lang='en')
   ```

2. **Reduce Model Size:**
   - Use mobile models instead of server models
   - Quantize models (if supported)

3. **Memory Management:**
   - Process images one at a time
   - Clear results after processing
   - Use streaming for large batches

---

## 📊 Estimated Costs

| Platform | Free Tier | Paid Tier | Best For |
|----------|-----------|-----------|----------|
| Streamlit Cloud | 1GB RAM, Limited hours | $20/mo (4GB RAM) | Demos, prototypes |
| Hugging Face | CPU (always on) | $0.60/hr GPU | ML apps, testing |
| Railway | $5 credit/mo | Pay-as-you-go | Quick deploys |
| Render | 512MB RAM | From $7/mo | Production |
| DigitalOcean | None | From $5/mo | Full control |
| AWS/GCP/Azure | Credits available | Variable | Enterprise |

---

## 🔧 Environment Variables

Create `.streamlit/secrets.toml` (local) or set in platform:

```toml
# API Keys (if needed)
OPENAI_API_KEY = "sk-..."

# Model paths
MODEL_PATH = "/app/inference_models"

# Performance
MAX_WORKERS = 4
CACHE_TTL = 3600
```

---

## 🚨 Common Issues

### Out of Memory:
- Use smaller models
- Process images in batches
- Increase platform memory limit

### Slow First Load:
- Pre-download models
- Use CDN for model files
- Enable proper caching

### Module Not Found:
- Check `packages.txt` for system deps
- Verify all Python packages in `requirements.txt`
- Check import paths

---

## 📝 Quick Start Checklist

- [ ] Create `requirements.txt`
- [ ] Create `.streamlit/config.toml`
- [ ] Create `packages.txt` (for Linux deps)
- [ ] Add `.gitignore`
- [ ] Test locally: `streamlit run streamlit_app.py`
- [ ] Choose deployment platform
- [ ] Push to GitHub
- [ ] Deploy!
- [ ] Test deployed app
- [ ] Monitor performance

---

## 🎯 Recommended Path

**For Quick Testing:**
→ Streamlit Community Cloud (free, 5 minutes to deploy)

**For Production:**
→ Docker on Railway/Render/DigitalOcean (scalable, cost-effective)

**For ML-Heavy Workloads:**
→ Hugging Face Spaces with GPU (optimized for ML)

---

## 📞 Support

- Streamlit Docs: https://docs.streamlit.io/
- PaddleOCR Docs: https://github.com/PaddlePaddle/PaddleOCR
- Deployment Issues: Check platform-specific logs

---

**Quick Deploy Command:**

```bash
# Streamlit Cloud
git push origin main  # Then deploy via UI

# Railway
railway up

# Render
render deploy

# Docker
docker-compose up -d
```

Good luck with your deployment! 🚀
