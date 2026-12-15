$ErrorActionPreference = 'Continue'
$fb = 'C:\SGL\platform-tools\fastboot.exe'
$img = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\memory16\candidate14\vendor_boot-14G-39612E4C.img'
$log = 'C:\SGL\快速访问\Documents\ChatGPT\小米pad 6s pro刷macOS\work\P1\storage\gptsurvey-restore-log.txt'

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
if ($hash -ne '41714C0AF51700CCE5390FE1766DCC3A206258591924264A485FAFF4F5EFA567') { throw "Normal vendor_boot hash mismatch: $hash" }
foreach ($part in @('vendor_boot','vendor_boot_a')) {
    $r = Invoke-FB -FBArgs @('flash',$part,$img) -Label "restore $part"
    if ($r.Code -ne 0 -or $r.Text -notmatch 'Finished') { throw "$part restore did not complete" }
}
$r = Invoke-FB -FBArgs @('reboot') -Label 'reboot'
if ($r.Code -ne 0) { throw 'reboot command failed' }
Write-Output 'NORMAL_VENDOR_BOOT_RESTORED_AND_REBOOTED'
