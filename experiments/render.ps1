$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime] | Out-Null
$methods = [System.WindowsRuntimeSystemExtensions].GetMethods()
function Wait-WinOperation($op,$type) {
    $method = $methods | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1} | Select-Object -First 1
    $method.MakeGenericMethod($type).Invoke($null,@($op)).GetAwaiter().GetResult()
}
New-Item -ItemType Directory -Force assets/print,tmp/pdfs | Out-Null
foreach ($pdf in Get-ChildItem references/*.pdf) {
    $file = Wait-WinOperation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdf.FullName)) ([Windows.Storage.StorageFile])
    $doc = Wait-WinOperation ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
    for ($i=0; $i -lt $doc.PageCount; $i++) {
        $p = $doc.GetPage($i)
        $stream = [Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]::new()
        $opt = [Windows.Data.Pdf.PdfPageRenderOptions]::new()
        if ($pdf.Name -like 'CV*') {$prefix='tmp/pdfs/brief';$opt.DestinationWidth=920}
        else {$prefix='assets/print/page';$opt.DestinationWidth=1800}
        $action = $p.RenderToStreamAsync($stream,$opt)
        $wait = $methods | Where-Object {$_.Name -eq 'AsTask' -and !$_.IsGenericMethod -and $_.GetParameters().Count -eq 1} | Select-Object -First 1
        $wait.Invoke($null,@($action)).Wait()
        $stream.Seek(0)
        $dest = [IO.File]::Create("$pwd/$prefix$($i+1).png")
        [IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream).CopyTo($dest)
        $dest.Dispose()
        $stream.Dispose()
        $p.Dispose()
    }
}
