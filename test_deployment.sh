#!/bin/bash
# Quick deployment test script

echo "🚀 PaddleOCR Deployment Test"
echo "=============================="
echo ""

# Check if running on Windows (Git Bash or WSL)
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    echo "Running on Windows..."
    PYTHON_CMD="python"
else
    PYTHON_CMD="python3"
fi

# Step 1: Check Python version
echo "1️⃣ Checking Python version..."
$PYTHON_CMD --version
echo ""

# Step 2: Create virtual environment (if not exists)
if [ ! -d ".venv" ]; then
    echo "2️⃣ Creating virtual environment..."
    $PYTHON_CMD -m venv .venv
    echo "✅ Virtual environment created"
else
    echo "2️⃣ Virtual environment already exists"
fi
echo ""

# Step 3: Activate virtual environment
echo "3️⃣ Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source .venv/Scripts/activate
else
    source .venv/bin/activate
fi
echo "✅ Virtual environment activated"
echo ""

# Step 4: Install dependencies
echo "4️⃣ Installing dependencies..."
pip install -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Step 5: Check Streamlit installation
echo "5️⃣ Checking Streamlit installation..."
streamlit --version
echo ""

# Step 6: Test app locally
echo "6️⃣ Starting Streamlit app..."
echo ""
echo "================================================"
echo "🎉 App should open at: http://localhost:8501"
echo "================================================"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

streamlit run streamlit_app.py
