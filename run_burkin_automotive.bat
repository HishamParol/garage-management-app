@echo off
cd /d "C:\Users\hisha\Projects\Burkin Auto"

REM Uncomment and update the line below if your project uses a virtual environment:
REM call "C:\Users\hisha\Projects\Burkin Auto\.venv\Scripts\activate.bat"

REM Open Google Chrome pointed at the local Streamlit address after a short startup pause
start "" cmd /c "timeout /t 2 /nobreak >nul && start chrome http://localhost:8501"

REM Start the Streamlit server on localhost port 8501
streamlit run main.py --server.address localhost --server.port 8501 --server.headless true