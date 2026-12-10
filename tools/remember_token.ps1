# 保存 Gitee 私人令牌（Windows DPAPI 加密，只有本机本账户能解密）
# 用法：右键“使用 PowerShell 运行”，或 powershell -ExecutionPolicy Bypass -File tools\remember_token.ps1
param([string]$Token)

$root = Split-Path -Parent $PSScriptRoot
$credFile = Join-Path $root ".git\dsh_cred.dpapi"

if (-not $Token) {
    $Token = Read-Host "粘贴 Gitee 私人令牌（不是密码）"
}
$Token = $Token.Trim()
if ($Token.Length -lt 8) { Write-Host "令牌太短，请检查" -ForegroundColor Red; exit 1 }

$sec = ConvertTo-SecureString $Token -AsPlainText -Force
$enc = ConvertFrom-SecureString $sec
Set-Content -Path $credFile -Value $enc -Encoding ASCII

Write-Host "已加密保存到 $credFile" -ForegroundColor Green
Write-Host "该文件只能被本机本 Windows 账户解密，且已被 .gitignore 排除，不会提交。"
