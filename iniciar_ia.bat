@echo off
cd /d %~dp0ia-servicio
if not exist venv (
  python -m venv venv
  call venv\Scripts\activate
  python -m pip install --upgrade pip
  pip install torch --index-url https://download.pytorch.org/whl/cpu || goto error
  pip install -r requirements.txt || goto error
) else (
  call venv\Scripts\activate
)
if not exist .env copy .env.example .env
uvicorn app.main:app --port 8001
goto :eof
:error
echo.
echo La instalacion fallo. Si el error menciona "Long Path", mueve el proyecto a una ruta corta
echo (por ejemplo C:\asistente-3059B), borra la carpeta ia-servicio\venv y vuelve a ejecutar este archivo.
pause
