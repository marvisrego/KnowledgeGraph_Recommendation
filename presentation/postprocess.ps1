param(
    [string]$PptxPath = "$(Split-Path -Parent $PSScriptRoot)\Writing\Thesis_Defence_Marvis_Rego.pptx",
    [string]$PdfPath = "$PSScriptRoot\qa\Thesis_Defence_Marvis_Rego.pdf"
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName Microsoft.Office.Interop.PowerPoint
Add-Type -AssemblyName Office

$resolvedPptx = (Resolve-Path -LiteralPath $PptxPath).Path
$pdfDirectory = Split-Path -Parent $PdfPath
if (-not (Test-Path -LiteralPath $pdfDirectory)) {
    New-Item -ItemType Directory -Path $pdfDirectory | Out-Null
}
$resolvedPdf = [System.IO.Path]::GetFullPath($PdfPath)

$powerPoint = New-Object -ComObject PowerPoint.Application
$powerPoint.Visible = [Microsoft.Office.Core.MsoTriState]::msoTrue
$presentation = $null
try {
    $presentation = $powerPoint.Presentations.Open(
        $resolvedPptx,
        [Microsoft.Office.Core.MsoTriState]::msoFalse,
        [Microsoft.Office.Core.MsoTriState]::msoFalse,
        [Microsoft.Office.Core.MsoTriState]::msoTrue
    )

    foreach ($slide in $presentation.Slides) {
        $transition = $slide.SlideShowTransition
        $transition.EntryEffect = [Microsoft.Office.Interop.PowerPoint.PpEntryEffect]::ppEffectFadeSmoothly
        $transition.Speed = [Microsoft.Office.Interop.PowerPoint.PpTransitionSpeed]::ppTransitionSpeedMedium
        $transition.AdvanceOnClick = [Microsoft.Office.Core.MsoTriState]::msoTrue
        $transition.AdvanceOnTime = [Microsoft.Office.Core.MsoTriState]::msoFalse
    }

    $presentation.Save()
    $presentation.SaveAs(
        $resolvedPdf,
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

Write-Output "Post-processed PPTX: $resolvedPptx"
Write-Output "Exported verification PDF: $resolvedPdf"
