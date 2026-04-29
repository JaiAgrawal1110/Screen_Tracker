@echo off
:: Quick launcher — activates venv if present, then starts the tracker
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)
python main.py %*
