$ErrorActionPreference = 'Continue'
$fb = 'C:\SGL\platform-tools\fastboot.exe'
$boot = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\memory16\candidate14-high\boot-loader-v4.img'
$log = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\memory16\device-test-20261215\flash-high-transcript.txt'
$out = & $fb flash boot_a $boot 2>&1 | ForEach-Object { $_.ToString() }
$code = $LASTEXITCODE
$out | Set-Content -LiteralPath $log -Encoding UTF8
$out | ForEach-Object { Write-Output $_ }
if ($code -ne 0 -or ($out -join "`n") -notmatch 'Finished') { throw "boot_a flash failed (exit $code)" }
$out2 = & $fb reboot 2>&1 | ForEach-Object { $_.ToString() }
$code2 = $LASTEXITCODE
$out2 | Add-Content -LiteralPath $log -Encoding UTF8
$out2 | ForEach-Object { Write-Output $_ }
if ($code2 -ne 0) { throw "reboot failed (exit $code2)" }
Write-Output 'HIGHBANK_BOOT_FLASHED_AND_REBOOTED'
