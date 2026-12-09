# Builds Contra_S\Launcher\GeneralsSX.ico and GeneralsSX_256.png from D:\Games\Command and Conquer - Generals\Ico\png\generals_sx_<N>x<N>.png.
# Run: powershell -ExecutionPolicy Bypass -File make_icon.ps1
Add-Type -AssemblyName System.Drawing
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$srcDir = "D:\Games\Command and Conquer - Generals\Ico\png"
$sizes = 16, 24, 32, 48, 64, 128, 256

$entries = @()
foreach ($s in $sizes) {
	$srcFile = Join-Path $srcDir ("generals_sx_{0}x{0}.png" -f $s)
	if (-not (Test-Path $srcFile)) { throw "Missing icon source: $srcFile" }
	if ($s -ge 256) {
		$bytes = [System.IO.File]::ReadAllBytes($srcFile)
		$entries += ,@($s, $bytes)
		Copy-Item -Force $srcFile (Join-Path $dir "GeneralsSX_256.png")
	} else {
		# Classic 32-bit DIB entry (BITMAPINFOHEADER + bottom-up BGRA + AND mask): compatible with Win32, WinForms, Explorer, Taskbar.
		$bmp = New-Object System.Drawing.Bitmap $srcFile
		$ms = New-Object System.IO.MemoryStream
		$bw = New-Object System.IO.BinaryWriter $ms
		$bw.Write([uint32]40); $bw.Write([int32]$s); $bw.Write([int32]($s * 2)); $bw.Write([uint16]1); $bw.Write([uint16]32)
		$bw.Write([uint32]0); $bw.Write([uint32]($s * $s * 4)); $bw.Write([int32]0); $bw.Write([int32]0); $bw.Write([uint32]0); $bw.Write([uint32]0)
		for ($y = $s - 1; $y -ge 0; $y--) {
			for ($x = 0; $x -lt $s; $x++) {
				$c = $bmp.GetPixel($x, $y)
				$bw.Write([byte]$c.B); $bw.Write([byte]$c.G); $bw.Write([byte]$c.R); $bw.Write([byte]$c.A)
			}
		}
		$maskRow = [int]([Math]::Ceiling($s / 32.0) * 4)
		for ($y = $s - 1; $y -ge 0; $y--) {
			$row = New-Object byte[] $maskRow
			for ($x = 0; $x -lt $s; $x++) {
				if ($bmp.GetPixel($x, $y).A -lt 128) {
					$row[[int][Math]::Floor($x / 8)] = $row[[int][Math]::Floor($x / 8)] -bor (0x80 -shr ($x % 8))
				}
			}
			$bw.Write($row)
		}
		$bw.Flush()
		$entries += ,@($s, $ms.ToArray())
		$ms.Dispose()
		$bmp.Dispose()
	}
}

$out = New-Object System.IO.MemoryStream
$w = New-Object System.IO.BinaryWriter $out
$w.Write([uint16]0); $w.Write([uint16]1); $w.Write([uint16]$entries.Count)
$offset = 6 + 16 * $entries.Count
foreach ($e in $entries) {
	$sz = $e[0]; $data = $e[1]
	$dim = if ($sz -ge 256) { 0 } else { $sz }
	$w.Write([byte]$dim); $w.Write([byte]$dim)
	$w.Write([byte]0); $w.Write([byte]0); $w.Write([uint16]1); $w.Write([uint16]32)
	$w.Write([uint32]$data.Length); $w.Write([uint32]$offset)
	$offset += $data.Length
}
foreach ($e in $entries) { $w.Write([byte[]]$e[1]) }
$w.Flush()
[System.IO.File]::WriteAllBytes((Join-Path $dir "GeneralsSX.ico"), $out.ToArray())
$out.Dispose()
"GeneralsSX.ico rebuilt: $($entries.Count) sizes ($( (Get-Item (Join-Path $dir 'GeneralsSX.ico')).Length ) bytes)"
