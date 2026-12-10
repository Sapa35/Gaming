# 自动同步：先 pull → 有改动则 commit → 再 push
# 令牌从 .git\dsh_cred.dpapi 解密读取（DPAPI，仅本机本账户可解）
# 用法：
#   tools\auto_push.ps1                 # 完整同步
#   tools\auto_push.ps1 -PushOnly       # 只推送（给 post-commit 钩子用）
#   tools\auto_push.ps1 -Quiet
param(
    [string]$Message = "",
    [switch]$NoCommit,
    [switch]$PushOnly,
    [switch]$Quiet
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$git  = Join-Path $root "tools\git\cmd\git.exe"
$cred = Join-Path $root ".git\dsh_cred.dpapi"
function Log($m) { if (-not $Quiet) { Write-Host $m } }

if (-not (Test-Path $git))  { Write-Host "找不到 git: $git" -ForegroundColor Red; exit 1 }
if (-not (Test-Path $cred)) { Write-Host "缺少令牌：请先运行 tools\remember_token.ps1" -ForegroundColor Red; exit 1 }

$enc   = (Get-Content $cred -Raw).Trim()
$sec   = ConvertTo-SecureString $enc
$token = (New-Object System.Management.Automation.PSCredential "x", $sec).GetNetworkCredential().Password

$remote = (& $git remote get-url origin | Out-String).Trim()
if ($remote -notmatch "gitee\.com/([^/]+)/(.+?)(\.git)?$") {
    Write-Host "origin 地址无法解析: $remote" -ForegroundColor Red; exit 1
}
$owner = $Matches[1]
$repo  = $Matches[2]
$user  = "gin886"
$authUrl = "https://${user}:${token}@gitee.com/$owner/$repo.git"
$env:GIT_TERMINAL_PROMPT = "0"

# 1) 同步远程（PushOnly 时跳过，避免在 post-commit 钩子里做 pull）
if (-not $PushOnly) {
    Log "[1/3] pull $owner/$repo ..."
    $pull = & $git -c credential.helper= pull --no-rebase $authUrl master 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "拉取失败（可能有冲突），已停止：" -ForegroundColor Yellow
        $pull | Select-Object -Last 6 | Write-Host
        exit 2
    }
} else {
    Log "[1/3] 跳过 pull（PushOnly）"
}

# 2) 提交本地改动
$changed = & $git status --porcelain
if ($changed -and -not $NoCommit -and -not $PushOnly) {
    if (-not $Message) { $Message = "chore: 自动同步 $(Get-Date -Format 'yyyy-MM-dd HH:mm')" }
    & $git add -A | Out-Null
    & $git commit -q -m $Message | Out-Null
    Log "[2/3] 已提交: $Message"
} elseif ($changed) {
    Log "[2/3] 有本地改动，跳过提交"
} else {
    Log "[2/3] 无本地改动"
}

# 3) 推送
Log "[3/3] push ..."
$out = & $git -c credential.helper= push $authUrl "master:master" 2>&1
if ($LASTEXITCODE -ne 0) {
    $out | Select-Object -Last 6 | Write-Host
    Write-Host "推送失败" -ForegroundColor Red
    exit 3
}
if (-not $Quiet) {
    $h = (& $git log --oneline -1 | Out-String).Trim()
    Write-Host "完成：$h" -ForegroundColor Green
}
exit 0
