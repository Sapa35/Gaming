@echo off
chcp 936 >nul
cd /d "%~dp0.."
echo 注册「每 30 分钟自动同步到 Gitee」计划任务...
schtasks /create /tn "TaoistZero-AutoSync" /sc minute /mo 30 /f ^
 /tr "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"%~dp0auto_push.ps1\" -Quiet"
if errorlevel 1 (
  echo 注册失败，可能需要管理员权限。可改用「开机自启」方案：更新并推送.bat 里手动运行一次即可。
) else (
  echo 已注册。查看：schtasks /query /tn "TaoistZero-AutoSync"
  echo 删除：schtasks /delete /tn "TaoistZero-AutoSync" /f
)
pause
