@echo off
REM ============================================================
REM  run_windows.bat
REM  Double-click this file to install dependencies and launch
REM  ASIRS without any virtual environment.
REM ============================================================

echo.
echo  ASIRS — Installing dependencies ...
echo.

pip install --upgrade pip
pip install dlib
pip install opencv-python face-recognition Pillow numpy

echo.
echo  Initialising database ...
python create_db.py

echo.
echo  Launching ASIRS ...
python main.py

pause
