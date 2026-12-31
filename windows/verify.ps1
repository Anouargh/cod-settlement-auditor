$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Invoke-Checked([string]$program, [string[]]$paramsList) {
    & $program @paramsList
    if ($LASTEXITCODE -ne 0) { throw "Failed: $program ($LASTEXITCODE)" }
}
foreach ($dir in 'dist','build','private-check','verified','env-test','env-build') {
    if (Test-Path $dir) { throw "Use a fresh source folder ($dir exists)" }
}
foreach ($role in 'test','build') {
    Invoke-Checked python @('-m','venv',"env-$role")
    $exe = ".\env-$role\Scripts\python.exe"
    Invoke-Checked $exe @('-m','pip','install','--only-binary=:all:','-r',"windows/$role.txt")
    Invoke-Checked $exe @('-m','pip','check')
}
$tester = '.\env-test\Scripts\python.exe'
Invoke-Checked $tester @('-m','unittest','discover','-s','tests','-v')
Invoke-Checked '.\env-build\Scripts\python.exe' @('windows/build.py')
$zip = 'COD-Settlement-Auditor-windows-x64-preview.zip'
New-Item -Type Directory private-check | Out-Null
Compress-Archive -Path dist\CODSettlementAuditor -DestinationPath "private-check\$zip"
Expand-Archive -Path "private-check\$zip" -DestinationPath 'private-check\Fresh copy'
Invoke-Checked $tester @('windows/smoke.py','private-check\Fresh copy\CODSettlementAuditor\CODSettlementAuditor.exe')
New-Item -Type Directory verified | Out-Null
Move-Item "private-check\$zip" verified
Move-Item windows-smoke.png verified
(Get-FileHash "verified\$zip" -Algorithm SHA256).Hash.ToLower() + "  $zip" | Set-Content "verified\$zip.sha256" -Encoding ascii
