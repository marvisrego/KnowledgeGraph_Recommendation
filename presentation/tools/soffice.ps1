$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName Microsoft.Office.Interop.PowerPoint
Add-Type -AssemblyName Office

$outDirectory = $null
$inputPath = $null
for ($i = 0; $i -lt $args.Count; $i++) {
    if ($args[$i] -eq '--outdir' -and $i + 1 -lt $args.Count) {
        $outDirectory = $args[$i + 1]
        $i++
        continue
    }
    if (-not $args[$i].StartsWith('--') -and $args[$i] -ne 'pdf') {
        $inputPath = $args[$i]
    }
}

if (-not $outDirectory -or -not $inputPath) {
    throw "Expected soffice-compatible --outdir and input PPTX arguments."
}

$resolvedInput = (Resolve-Path -LiteralPath $inputPath).Path
if (-not (Test-Path -LiteralPath $outDirectory)) {
    New-Item -ItemType Directory -Path $outDirectory | Out-Null
}
$pdfPath = Join-Path ([System.IO.Path]::GetFullPath($outDirectory)) (([System.IO.Path]::GetFileNameWithoutExtension($resolvedInput)) + '.pdf')

$powerPoint = New-Object -ComObject PowerPoint.Application
$presentation = $null
try {
    $powerPoint.Visible = [Microsoft.Office.Core.MsoTriState]::msoTrue
    $presentation = $powerPoint.Presentations.Open(
        $resolvedInput,
        [Microsoft.Office.Core.MsoTriState]::msoFalse,
        [Microsoft.Office.Core.MsoTriState]::msoFalse,
        [Microsoft.Office.Core.MsoTriState]::msoTrue
    )
    $presentation.SaveAs(
        $pdfPath,
        [Microsoft.Office.Interop.PowerPoint.PpSaveAsFileType]::ppSaveAsPDF,
        [Microsoft.Office.Core.MsoTriState]::msoTrue
    )
}
finally {
    if ($null -ne $presentation) {
        $presentation.Close()
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($presentation)
    }
    $powerPoint.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($powerPoint)
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
