# Script sinh chung chi CA tu ky & chung chi Server cho MQTTS cong 8883 (TV 3)
# Yeu cau: da cai OpenSSL (co san trong Git for Windows: C:\Program Files\Git\usr\bin\openssl.exe)

param(
    [string]$ServerIP = "192.168.1.100"
)

$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $dir

$openssl = (Get-Command openssl -ErrorAction SilentlyContinue)
if (-not $openssl) {
    $gitOpenSsl = "C:\Program Files\Git\usr\bin\openssl.exe"
    if (Test-Path $gitOpenSsl) { $openssl = $gitOpenSsl }
    else { throw "Khong tim thay openssl. Hay cai Git for Windows hoac OpenSSL." }
}

Write-Host "1) Sinh Root CA (ca.key, ca.crt)..."
& $openssl genrsa -out ca.key 2048
& $openssl req -x509 -new -nodes -key ca.key -sha256 -days 365 -subj "/CN=SmartRoom-IT4735-CA" -out ca.crt

Write-Host "2) Sinh Server Cert cho localhost va IP $ServerIP..."
@"
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage=digitalSignature,keyEncipherment
subjectAltName=DNS:localhost,IP:127.0.0.1,IP:$ServerIP
"@ | Out-File -Encoding ascii san.ext

& $openssl genrsa -out server.key 2048
& $openssl req -new -key server.key -subj "/CN=$ServerIP" -out server.csr
& $openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 365 -sha256 -extfile san.ext

Remove-Item -Force server.csr, san.ext -ErrorAction SilentlyContinue
Pop-Location
Write-Host "HOAN TAT! Copy noi dung ca.crt cho TV 2 dan vao firmware/include/ca_cert.h (KHONG commit *.key)."
