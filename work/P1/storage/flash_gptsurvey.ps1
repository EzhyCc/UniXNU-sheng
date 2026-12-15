$ErrorActionPreference = 'Continue'
$fb = 'C:\SGL\platform-tools\fastboot.exe'
$img = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\storage\vendor_boot-gptsurvey.img'
$log = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\storage\gptsurvey-flash-log.txt'

function Invoke-FB {
    param([string[]]$FBArgs, [string]$Label)
    $output = & $fb @FBArgs 2>&1 | ForEach-Object { $_.ToString() }
    $code = $LASTEXITCODE
    $text = ($output -join "`n")
    Add-Content -LiteralPath $log -Value "=== $Label (exit $code) ===" -Encoding UTF8
    Add-Content -LiteralPath $log -Value $text -Encoding UTF8
    Write-Output "=== $Label (exit $code) ==="
    Write-Output $text
    return [pscustomobject]@{ Text = $text; Code = $code }
}

$devices = & $fb devices 2>&1 | Out-String
if ($devices -notmatch 'd48878fe\s+fastboot') { throw "Expected fastboot d48878fe; got: $devices" }
$hash = (Get-FileHash -LiteralPath $img -Algorithm SHA256).Hash
if ($hash -ne '3C14E6ED39C29293A89358A138A0EDA465171CC6EFD8E5A621DF6DADBAB4D325') { throw "Diagnostic image hash mismatch: $hash" }
$slot = Invoke-FB -FBArgs @('getvar','current-slot') -Label 'getvar current-slot'
if ($slot.Text -notmatch 'current-slot:\s*a') { throw 'Current slot is not a; stopping' }

foreach ($part in @('vendor_boot','vendor_boot_a')) {
    $r = Invoke-FB -FBArgs @('flash',$part,$img) -Label "flash $part"
    if ($r.Code -ne 0 -or $r.Text -notmatch 'Finished') { throw "$part flash did not complete" }
}
$r = Invoke-FB -FBArgs @('reboot') -Label 'reboot'
if ($r.Code -ne 0) { throw 'reboot command failed' }
Write-Output 'GPT_DIAGNOSTIC_FLASHED_AND_REBOOTED'
