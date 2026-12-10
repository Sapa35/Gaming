@echo off
chcp 936 >nul
cd /d "%~dp0"
set GIT=tools\git\cmd\git.exe
echo ============================================
echo  首次推送：把本地 master 推到 Gitee
echo  浏览器/登录框弹出时，用你的 Gitee 账号登录一次
echo ============================================
"%GIT%" push -u origin master
echo.
echo 如果提示成功，以后就双击「更新并推送.bat」即可。
pause
