@echo off
cd /d "%~dp0"
call "%USERPROFILE%\miniconda3\condabin\conda.bat" activate ocr311
if errorlevel 1 exit /b 1
if "%~1"=="" (
  python -m ar_wordsearch --source assets/examples/example_1.png --words words.txt
) else (
  python -m ar_wordsearch %*
)