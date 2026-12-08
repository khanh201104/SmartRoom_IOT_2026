# Build firmware va ghep thanh 1 file flash day du cho Wokwi.
#
# Ly do: neu chi nap firmware.bin (app o 0x10000), Wokwi tu dung bang phan vung
# mac dinh cua no -> khong co phan vung "spiffs" -> TV 2 bao
# "Khong mount duoc LittleFS". Ghep bootloader + bang phan vung cua du an +
# boot_app0 + app thanh firmware.merged.bin (nap tu dia chi 0x0) de Wokwi dung
# dung bang phan vung trong partitions.bin cua PlatformIO.
#
# Cach dung (tu thu muc goc repo):  powershell -File firmware\wokwi\build_wokwi.ps1
# Sau do Wokwi: Start Simulator (wokwi.toml da tro toi firmware.merged.bin).

$ErrorActionPreference = "Stop"
$fw    = Resolve-Path (Join-Path $PSScriptRoot "..")
$build = Join-Path $fw ".pio\build\esp32dev"
$pkgs  = Join-Path $env:USERPROFILE ".platformio\packages"

Push-Location $fw
try {
    pio run
    if ($LASTEXITCODE -ne 0) { throw "pio run that bai" }

    # Dia chi chuan cua ESP32 (Arduino): bootloader 0x1000, bang phan vung 0x8000,
    # otadata (boot_app0) 0xE000, app 0x10000.
    & (Join-Path $pkgs "tool-esptool\esptool.exe") --chip esp32 merge-bin `
        -o (Join-Path $build "firmware.merged.bin") --flash-mode dio --flash-size 4MB `
        0x1000  (Join-Path $build "bootloader.bin") `
        0x8000  (Join-Path $build "partitions.bin") `
        0xe000  (Join-Path $pkgs "framework-arduinoespressif32\tools\partitions\boot_app0.bin") `
        0x10000 (Join-Path $build "firmware.bin")
    if ($LASTEXITCODE -ne 0) { throw "esptool merge-bin that bai" }
    Write-Host "OK: $build\firmware.merged.bin"
}
finally {
    Pop-Location
}
