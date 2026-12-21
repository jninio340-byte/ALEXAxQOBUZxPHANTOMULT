#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Destination)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$pics = @()
$dimensions = @(16,24,32,48,64,128,256)
foreach ($n in $dimensions) {
    $bmp = [Drawing.Bitmap]::new($n,$n)
    $g = [Drawing.Graphics]::FromImage($bmp)
    $fond = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(0,104,82))
    $stylo = [Drawing.Pen]::new([Drawing.Color]::FromArgb(193,255,225),[single]8.8)
    $forme = [Drawing.Drawing2D.GraphicsPath]::new()
    $buf = [IO.MemoryStream]::new()
    try {
        $g.SmoothingMode = 'AntiAlias'
        $g.ScaleTransform(($n/128),($n/128))
        $forme.AddArc(2,2,52,52,180,90)
        $forme.AddArc(74,2,52,52,270,90)
        $forme.AddArc(74,74,52,52,0,90)
        $forme.AddArc(2,74,52,52,90,90)
        $forme.CloseFigure()
        $g.FillPath($fond,$forme)
        $stylo.StartCap = 'Round'
        $stylo.EndCap = 'Round'
        $hauteurs = @(10,26,40,28,12)
        for ($i=0; $i -lt 5; $i++) {
            $x = 26+19*$i
            $g.DrawLine($stylo,$x,(64-$hauteurs[$i]),$x,(64+$hauteurs[$i]))
        }
        $bmp.Save($buf,[Drawing.Imaging.ImageFormat]::Png)
        $pics += ,$buf.ToArray()
    } finally { $g.Dispose(); $bmp.Dispose(); $forme.Dispose(); $buf.Dispose(); $stylo.Dispose(); $fond.Dispose() }
}
$flux = [IO.BinaryWriter]::new([IO.File]::Create($Destination))
try {
    $flux.Write([uint16]0)
    $flux.Write([uint16]1)
    $flux.Write([uint16]$pics.Count)
    $position = 6+16*$pics.Count
    for ($i=0; $i -lt $pics.Count; $i++) {
        $flux.Write([byte]($dimensions[$i]%256))
        $flux.Write([byte]($dimensions[$i]%256))
        $flux.Write([uint16]0)
        $flux.Write([uint16]1)
        $flux.Write([uint16]32)
        $flux.Write([int]$pics[$i].Length)
        $flux.Write([int]$position)
        $position += $pics[$i].Length
    }
    foreach ($pic in $pics) { $flux.Write([byte[]]$pic) }
} finally { $flux.Dispose() }
