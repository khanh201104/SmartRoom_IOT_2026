# Script sinh chung chi CA tu ky & chung chi Server (PKCS#8) cho MQTTS cong 8883 (TV 3)
# Yeu cau: da cai OpenSSL (co san trong Git for Windows: C:\Program Files\Git\usr\bin\openssl.exe)

param(
    [string]$ServerIP = ""
)

$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $dir

if (-not $ServerIP) {
    $detected = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.InterfaceAlias -match "Wi-Fi|Ethernet" -and $_.IPAddress -notlike "169.254.*" -and $_.IPAddress -notlike "127.*" } |
        Select-Object -First 1 -ExpandProperty IPAddress
    $ServerIP = if ($detected) { $detected } else { "192.168.0.104" }
}

$opensslCmd = Get-Command openssl -ErrorAction SilentlyContinue
if ($opensslCmd) {
    $openssl = $opensslCmd.Source
} else {
    $gitOpenSsl = "C:\Program Files\Git\usr\bin\openssl.exe"
    if (Test-Path $gitOpenSsl) { $openssl = $gitOpenSsl }
    else { throw "Khong tim thay openssl. Hay cai Git for Windows hoac OpenSSL." }
}

function Invoke-OpenSsl {
    param([string[]]$ArgsList)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $out = & $openssl @ArgsList 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    $out | ForEach-Object { Write-Host $_ }
    if ($code -ne 0) {
        throw "OpenSSL that bai (exit code $code) voi tham so: $($ArgsList -join ' ')"
    }
}

Write-Host "1) Sinh Root CA (ca.key, ca.crt) chuan X.509 v3 (BasicConstraints + KeyUsage)..."
@"
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
"@ | Out-File -Encoding ascii ca.ext

Invoke-OpenSsl @("genrsa", "-out", "ca.key", "2048")
Invoke-OpenSsl @("req", "-new", "-key", "ca.key", "-subj", "/CN=SmartRoom-IT4735-CA", "-out", "ca.csr")
Invoke-OpenSsl @("x509", "-req", "-in", "ca.csr", "-signkey", "ca.key", "-sha256", "-days", "365", "-extfile", "ca.ext", "-out", "ca.crt")

Write-Host "2) Sinh Server Cert cho localhost, 127.0.0.1 va IP $ServerIP..."
@"
authorityKeyIdentifier=keyid,issuer
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,IP:127.0.0.1,IP:$ServerIP
"@ | Out-File -Encoding ascii san.ext

Invoke-OpenSsl @("genrsa", "-out", "server_rsa.key", "2048")
Invoke-OpenSsl @("req", "-new", "-key", "server_rsa.key", "-subj", "/CN=$ServerIP", "-out", "server.csr")
Invoke-OpenSsl @("x509", "-req", "-in", "server.csr", "-CA", "ca.crt", "-CAkey", "ca.key", "-CAcreateserial", "-out", "server.crt", "-days", "365", "-sha256", "-extfile", "san.ext")

# ThingsBoard/Netty PEM yeu cau private key chuan PKCS#8 (-----BEGIN PRIVATE KEY-----) khong mat khau
Invoke-OpenSsl @("pkcs8", "-topk8", "-nocrypt", "-in", "server_rsa.key", "-out", "server.key")

Remove-Item -Force ca.csr, ca.ext, server.csr, san.ext, server_rsa.key -ErrorAction SilentlyContinue
Write-Host "3) Xac minh Server Cert voi Root CA:"
Invoke-OpenSsl @("verify", "-CAfile", "ca.crt", "server.crt")

Pop-Location
Write-Host "HOAN TAT! Copy noi dung ca.crt cho TV 2 dan vao firmware/include/ca_cert.h (KHONG commit *.key)."
