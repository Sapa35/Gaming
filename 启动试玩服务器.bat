@echo off
chcp 936 >nul
cd /d "%~dp0deploy"
echo ============================================
echo   赛博道士 试玩本地服务器
echo   电脑打开:  http://127.0.0.1:8080/
echo   手机打开:  同一 WiFi 下用 http://本机IP:8080/
echo   （关闭本窗口即停止服务）
echo ============================================
set PY=C:\Users\MLTZ\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe
if exist "%PY%" (
  "%PY%" -m http.server 8080 --bind 0.0.0.0
) else (
  python -m http.server 8080 --bind 0.0.0.0
)
pause
