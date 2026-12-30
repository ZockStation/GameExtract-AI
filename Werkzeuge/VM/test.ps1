# VM only
$ErrorActionPreference='Stop'
function Test-Group($a) { $a | Group-Object | Sort-Object Name | ForEach-Object { "$($_.Name):$($_.Count)" } }
Test-Group @(3,2,2,1)
if (Test-Path '/mnt/host') {throw 'host'}
Get-Content /proc/net/dev
