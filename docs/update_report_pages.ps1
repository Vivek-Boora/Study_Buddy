# Fills the page-number placeholders (PGX_<key>_X) in the report's contents and lists.
# Each placeholder has a matching bookmark pg_<key>; Word reports the page it lands on.
# Keys starting with fm_ are front matter and use roman numerals.
param([string]$Path)

function To-Roman([int]$n) {
    $map = @(@(10, 'x'), @(9, 'ix'), @(5, 'v'), @(4, 'iv'), @(1, 'i'))
    $s = ''
    foreach ($pair in $map) { while ($n -ge $pair[0]) { $s += $pair[1]; $n -= $pair[0] } }
    return $s
}

$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $doc = $word.Documents.Open($Path)
    $doc.Repaginate()
    $pages = @{}
    foreach ($bm in $doc.Bookmarks) {
        if ($bm.Name -like 'pg_*') {
            $key = $bm.Name.Substring(3)
            # 1 = wdActiveEndAdjustedPageNumber: honours each section's own numbering
            $pages[$key] = $bm.Range.Information(1)
        }
    }
    foreach ($key in $pages.Keys) {
        $value = if ($key -like 'fm_*') { To-Roman $pages[$key] } else { [string]$pages[$key] }
        $find = $doc.Content.Find
        [void]$find.Execute("PGX_${key}_X", $true, $false, $false, $false, $false, $true, 1, $false, $value, 2)
    }
    $doc.Fields.Update() | Out-Null
    $doc.Save()
    "pages filled: $($pages.Count); total pages: $($doc.ComputeStatistics(2))"
    $doc.Close()
} finally {
    $word.Quit()
}
