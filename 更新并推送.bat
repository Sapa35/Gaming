@echo off
chcp 936 >nul
cd /d "%~dp0"
set GIT=tools\git\cmd\git.exe
echo [1/4] 同步远程（必须先做）...
"%GIT%" pull --no-rebase origin master
if errorlevel 1 (
  echo.
  echo !! 拉取失败：可能有冲突。请先解决冲突文件里的 ^<^<^<^< 标记，再重新运行。
  pause
  exit /b 1
)
echo [2/4] 暂存全部修改...
"%GIT%" add -A
echo.
echo 提示：本次改动请同步写进 README.md 的「版本变更记录」
set /p MSG=请输入提交说明（例：feat: 新增冲刺）: 
if "%MSG%"=="" set MSG=chore: 日常更新
"%GIT%" commit -m "%MSG%"
echo [3/4] 推送到 master...
"%GIT%" push origin master
echo.
echo [4/4] 完成。工作区状态：
"%GIT%" status --short
pause
