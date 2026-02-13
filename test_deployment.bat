@echo off
REM Quick deployment test script for Windows

echo ==============================
echo PaddleOCR Deployment Test
echo ==============================
echo.

REM Step 1: Check Python version
echo 1. Checking Python version...
python --version
echo.

REM Step 2: Create virtual environment (if not exists)
if not exist ".venv" (
    echo 2. Creating virtual environment...
    python -m venv .venv
    echo Virtual environment created
) else (
    echo 2. Virtual environment already exists
)
echo.

REM Step 3: Activate virtual environment
echo 3. Activating virtual environment...
call .venv\Scripts\activate.bat
echo Virtual environment activated
echo.

REM Step 4: Install dependencies
echo 4. Installing dependencies...
pip install -r requirements.txt
echo Dependencies installed
echo.

REM Step 5: Check Streamlit installation
echo 5. Checking Streamlit installation...
streamlit --version
echo.

REM Step 6: Test app locally
echo 6. Starting Streamlit app...
echo.
echo ================================================
echo App should open at: http://localhost:8501
echo ================================================
echo.
echo Press Ctrl+C to stop the server
echo.

streamlit run streamlit_app.py
