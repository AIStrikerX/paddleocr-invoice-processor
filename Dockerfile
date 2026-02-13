FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies required for OpenCV and PaddleOCR
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better Docker caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Clone PaddleOCR repository
RUN git clone --depth=1 https://github.com/PaddlePaddle/PaddleOCR.git PaddleOCR_repo

# Copy application code
COPY *.py ./
COPY .streamlit/ ./.streamlit/

# Create necessary directories
RUN mkdir -p \
    ocr_structure_results \
    ocr_text_output \
    ocr_structure_results_streamlit_runtime \
    inference_models \
    images

# Copy inference models (if you have them locally)
# Comment this out if models will be downloaded on first run
COPY inference_models/ ./inference_models/

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Set environment variables
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Run Streamlit app
CMD ["streamlit", "run", "streamlit_app.py"]
