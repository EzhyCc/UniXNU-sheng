$ErrorActionPreference = 'Continue'
$fb = 'C:\SGL\platform-tools\fastboot.exe'
$cand = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\memory16\candidate14'
$log = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\memory16\device-test-20261215'
$boot = Join-Path $cand 'boot-loader-v4.img'
$vendor = Join-Path $cand 'vendor_boot-14G-39612E4C.img'
$state = Join-Path $log 'pre-flash-state.txt'
$transcript = Join-Path $log 'flash-transcript.txt'

function Invoke-FB {
    param([string[]]$FBArgs, [string]$Label, [string]$File)
    $output = & $fb @FBArgs 2>&1 | ForEach-Object { $_.ToString() }
    $code = $LASTEXITCODE
    $text = ($output -join "`n")
    Add-Content -LiteralPath $File -Value "=== $Label (exit $code) ===" -Encoding UTF8
    Add-Content -LiteralPath $File -Value $text -Encoding UTF8
    Write-Output "=== $Label (exit $code) ==="
    Write-Output $text
    return [pscustomobject]@{ Text = $text; Code = $code }
}

$devices = & $fb devices 2>&1 | Out-String
if ($devices -notmatch 'd48878fe\s+fastboot') { throw "Expected fastboot serial d48878fe; got: $devices" }

$stateLines = @()
foreach ($v in @('product','current-slot','slot-successful:a','slot-successful:b','unlocked','partition-type:boot_a','partition-size:boot_a','partition-type:vendor_boot','partition-size:vendor_boot','partition-type:vendor_boot_a','partition-size:vendor_boot_a','partition-type:vendor_boot_b','partition-size:vendor_boot_b')) {
    $r = Invoke-FB -FBArgs @('getvar',$v) -Label "getvar $v" -File $state
    if ($v -eq 'current-slot' -and $r.Text -notmatch 'current-slot:\s*a') { throw "Active slot is not a; refusing to use slot-a targets" }
}
if (-not (Test-Path -LiteralPath $boot)) { throw "Missing $boot" }
if (-not (Test-Path -LiteralPath $vendor)) { throw "Missing $vendor" }
$bootHash = (Get-FileHash -LiteralPath $boot -Algorithm SHA256).Hash
$vendorHash = (Get-FileHash -LiteralPath $vendor -Algorithm SHA256).Hash
if ($bootHash -ne 'AEBCD95EEE7F6F9E1029AEFE36B05582BFDE5014DF9055EC28EB2CB0E31598C3') { throw "boot hash mismatch: $bootHash" }
if ($vendorHash -ne '41714C0AF51700CCE5390FE1766DCC3A206258591924264A485FAFF4F5EFA567') { throw "vendor_boot hash mismatch: $vendorHash" }

$r = Invoke-FB -FBArgs @('flash','boot_a',$boot) -Label 'flash boot_a' -File $transcript
if ($r.Code -ne 0 -or $r.Text -notmatch 'Finished') { throw 'boot_a flash did not complete; stopping before vendor_boot' }

$r = Invoke-FB -FBArgs @('flash','vendor_boot',$vendor) -Label 'flash vendor_boot' -File $transcript
if ($r.Code -ne 0 -or $r.Text -notmatch 'Finished') { throw 'vendor_boot flash did not complete; stopping before vendor_boot_a' }

$r = Invoke-FB -FBArgs @('flash','vendor_boot_a',$vendor) -Label 'flash vendor_boot_a' -File $transcript
if ($r.Code -ne 0 -or $r.Text -notmatch 'Finished') { throw 'vendor_boot_a flash did not complete; not rebooting' }

Add-Content -LiteralPath $transcript -Value ("boot_sha256=$bootHash") -Encoding UTF8
Add-Content -LiteralPath $transcript -Value ("vendor_boot_sha256=$vendorHash") -Encoding UTF8

$r = Invoke-FB -FBArgs @('reboot') -Label 'reboot' -File $transcript
if ($r.Code -ne 0) { throw 'reboot command failed' }
Write-Output 'FLASH_AND_REBOOT_ISSUED'
