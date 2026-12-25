@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dang cai thu vien (chi lau o lan dau)...
python -m pip install -r requirements.txt
if errorlevel 1 (echo LOI: khong cai duoc thu vien. Kiem tra Python da cai va co trong PATH. & pause & exit /b 1)
python -m streamlit run app.py
pause
