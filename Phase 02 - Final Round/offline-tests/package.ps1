$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Join-Path $PSScriptRoot '..')

$firmwareFiles = [ordered]@{
    'guardianbot-esp32s3.factory.bin' = 'firmware/esp32s3_brain/.pio/build/esp32s3_brain/firmware.factory.bin'
    'guardianbot-esp32s3-web.factory.bin' = 'firmware/esp32s3_brain/.pio/build/esp32s3_brain_web/firmware.factory.bin'
    'guardianbot-esp32s3-testbench.factory.bin' = 'firmware/esp32s3_testbench/.pio/build/esp32s3_testbench/firmware.factory.bin'
    'guardianbot-mega-build51.hex' = 'firmware/mega_body/.pio/build/mega_body/firmware.hex'
}
foreach ($name in $firmwareFiles.Keys) {
    $inputFile = $firmwareFiles[$name]
    $destination = Join-Path 'offline-release' $name
    Copy-Item -LiteralPath $inputFile -Destination $destination
    $hash = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    if ($hash -ne (Get-FileHash -LiteralPath $inputFile -Algorithm SHA256).Hash) {
        throw "Copied file failed checksum comparison. $name"
    }
    [PSCustomObject]@{ Name = $name; SHA256 = $hash }
}
