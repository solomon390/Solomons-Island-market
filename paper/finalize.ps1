$ErrorActionPreference = "Stop"
$path = "C:\Users\selem\Downloads\Aftermarket-main\Solomons_Island_Market_Paper.docx"
$pdf  = "C:\Users\selem\Downloads\Aftermarket-main\Solomons_Island_Market_Paper.pdf"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($path, $false, $false)
    if ($doc.TablesOfContents.Count -gt 0) {
        $toc = $doc.TablesOfContents.Item(1)
        $toc.Update() | Out-Null
        foreach ($name in @("TOC 1", "TOC 2")) {
            try {
                $st = $doc.Styles.Item($name)
                $st.Font.Name = "Times New Roman"
                $st.Font.Size = 10.5
                $st.ParagraphFormat.LineSpacingRule = 0
                $st.ParagraphFormat.SpaceBefore = 0
                $st.ParagraphFormat.SpaceAfter = 2
            } catch { }
        }
        $toc.Update() | Out-Null
    }
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    $words = $doc.ComputeStatistics(0)
    Write-Output "PAGES=$pages"
    Write-Output "WORDS=$words"
    $doc.Save()
    $doc.ExportAsFixedFormat($pdf, 17)
    $doc.Close(0)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
