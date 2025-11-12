# === diano_pos daily backup ===

# >>> EDIT these paths <<<
$ProjectRoot = "C:\Users\GigaByte Computers\diano_pos"          # your Django project
$PythonExe   = "C:\Python313\python.exe"  # your python/venv
$BackupRoot  = "E:\diano_backups"                               # backup folder you made
$DbPath      = "C:\Users\GigaByte Computers\diano_pos\db.sqlite3" # database file

$DateStamp = Get-Date -Format "yyyy-MM-dd_HH-mm"
$Dest = Join-Path $BackupRoot $DateStamp
New-Item -ItemType Directory -Force -Path $Dest | Out-Null

# 1) Dump database to JSON
Push-Location $ProjectRoot
& $PythonExe manage.py dumpdata --natural-foreign --natural-primary --indent 2 > (Join-Path $Dest "dumpdata.json")
Pop-Location

# 2) Copy SQLite database file
Copy-Item $DbPath (Join-Path $Dest "db.sqlite3") -Force

# 3) Copy uploaded media files
$MediaRoot = "$ProjectRoot\media"
if (Test-Path $MediaRoot) {
    robocopy $MediaRoot (Join-Path $Dest "media") /E
}

# 4) Zip the backup
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($Dest, "$Dest.zip")
Remove-Item $Dest -Recurse -Force

# 5) Delete backups older than 14 days
Get-ChildItem $BackupRoot -Filter *.zip | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-14) } | Remove-Item
