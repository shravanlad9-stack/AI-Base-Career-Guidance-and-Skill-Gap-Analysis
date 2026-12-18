param(
    [string]$ModelDirectory = "models/all-MiniLM-L6-v2"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$revision = "855bcf54d21334332f75db10bdd48970ff0ef547"
$modelHash = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
$modelUri = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/$revision/onnx/model.onnx"
$vocabUri = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/$revision/vocab.txt"

$modelPath = Join-Path $ModelDirectory "model.onnx"
$vocabPath = Join-Path $ModelDirectory "vocab.txt"
New-Item -ItemType Directory -Path $ModelDirectory -Force | Out-Null

Write-Host "Downloading the pinned all-MiniLM-L6-v2 ONNX model (~90 MB)..."
Invoke-WebRequest -Uri $modelUri -OutFile $modelPath
$actualHash = (Get-FileHash -LiteralPath $modelPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualHash -ne $modelHash) {
    Remove-Item -LiteralPath $modelPath -Force
    throw "Model checksum mismatch. Expected $modelHash but got $actualHash."
}

Write-Host "Downloading the matching WordPiece vocabulary..."
Invoke-WebRequest -Uri $vocabUri -OutFile $vocabPath
if ((Get-Item -LiteralPath $vocabPath).Length -lt 1000) {
    Remove-Item -LiteralPath $vocabPath -Force
    throw "The downloaded vocabulary file is unexpectedly small."
}
Write-Host "SBERT files are ready in $ModelDirectory"
