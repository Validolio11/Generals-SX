# Contra SX: checksum of every file that changes the game logic, so two players can compare before an online game.
# Different numbers = "mismatch" in the middle of the game. Run Contra_S\Check_Files.bat (no python needed).
# Not included (client-side only, may differ): language/hotkey archives, control bar, music, voices, textures,
# Contra_S UI scale, and MaxCameraHeight in GameData.ini (the Contra launcher's camera setting).
$ErrorActionPreference = 'Stop'
$game = Split-Path (Split-Path $PSScriptRoot)
$parts = @('generals.ctr', '!!!Contra_S', '!!ContraXBeta2_Patch1', '!ContraXBeta2_AI', '!ContraXBeta2_INI',
           '!ContraXBeta2_GameData', '!ContraXBeta2_Maps', '!ContraXBeta2_W3D', 'INIZH')
$md5 = [System.Security.Cryptography.MD5]::Create()
$latin1 = [System.Text.Encoding]::GetEncoding(28591)

function Get-Short([byte[]]$bytes) { ($md5.ComputeHash($bytes)[0..3] | ForEach-Object { $_.ToString('X2') }) -join '' }

$lines = @(); $all = New-Object System.Text.StringBuilder
foreach ($p in $parts) {
    $path = $null
    foreach ($ext in @('', '.big', '.ctr')) {
        $c = Join-Path $game ($p + $ext)
        if ((Test-Path -LiteralPath $c -PathType Leaf)) { $path = $c; break }
    }
    if (-not $path) { $h = 'NONE' }
    elseif ($p -eq '!ContraXBeta2_GameData') {
        # one file inside; hash its text without the camera height line (the launcher rewrites it)
        $b = [System.IO.File]::ReadAllBytes($path)
        $off = ([int]$b[16] -shl 24) -bor ([int]$b[17] -shl 16) -bor ([int]$b[18] -shl 8) -bor [int]$b[19]
        $text = $latin1.GetString($b, $off, $b.Length - $off)
        $text = [regex]::Replace($text, '(?im)^\s*MaxCameraHeight\s*=.*$', '')
        $h = Get-Short $latin1.GetBytes($text)
    }
    else {
        $s = [System.IO.File]::OpenRead($path)
        try { $h = ($md5.ComputeHash($s)[0..3] | ForEach-Object { $_.ToString('X2') }) -join '' } finally { $s.Close() }
    }
    $lines += ('  {0,-26} {1}' -f $p, $h)
    [void]$all.Append($p + '=' + $h + ';')
}
$total = Get-Short ([System.Text.Encoding]::UTF8.GetBytes($all.ToString()))
$out = @(('Contra SX - перевірка файлів гри (' + (Get-Date -Format 'yyyy-MM-dd HH:mm') + ')'), '',
         ('  ЗАГАЛЬНЕ ЧИСЛО: ' + $total), '',
         '  Порівняйте ЗАГАЛЬНЕ ЧИСЛО з другом. Однакове - файли гри однакові.',
         '  Різне - знайдіть рядок нижче, що відрізняється, і оновіть той файл (пакет Contra_S_package.zip',
         '  або Contra того самого видання).', '') + $lines
$out | ForEach-Object { Write-Host $_ }
$out | Out-File -FilePath (Join-Path (Split-Path $PSScriptRoot) 'check_files.txt') -Encoding utf8
