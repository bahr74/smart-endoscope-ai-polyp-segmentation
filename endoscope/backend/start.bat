@echo off
echo Starting Smart Endoscope Backend...
echo.
set TF_CPP_MIN_LOG_LEVEL=2
set SM_FRAMEWORK=tf.keras

cd /d %~dp0

if exist "..\..\venv312\Scripts\python.exe" (
	"..\..\venv312\Scripts\python.exe" app.py
) else if exist "..\..\.venv\Scripts\python.exe" (
	"..\..\.venv\Scripts\python.exe" app.py
) else (
	py -3 app.py
)

pause
