# DITA to Markdown transformation - Simple version
# Try with the exercises map file

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "  DITA to Markdown Transformation" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Green

# Load environment variables from .env file
$envFile = ".env"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match '^([^#][^=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }
}

# Configuration
$DITA_OT_HOME = $env:DITA_OT_HOME
$DITA_SOURCE_DIR = $env:DITA_SOURCE_DIR
$OUTPUT_DIR = "$env:OUTPUT_DIR\markdown"

# Use the simpler exercises ditamap
$INPUT_MAP = "$DITA_SOURCE_DIR\map-exercises.ditamap"

Write-Host "Configuration:" -ForegroundColor Cyan
Write-Host "  DITA-OT Home: $DITA_OT_HOME"
Write-Host "  Input Map: $INPUT_MAP"
Write-Host "  Output Dir: $OUTPUT_DIR`n"

# Validate paths
if (-not (Test-Path $INPUT_MAP)) {
    Write-Host "Error: Input map not found at $INPUT_MAP" -ForegroundColor Red
    exit 1
}

# Create output directory
New-Item -ItemType Directory -Force -Path $OUTPUT_DIR | Out-Null

# Run DITA-OT transformation
Write-Host "Running DITA-OT transformation..." -ForegroundColor Yellow

$ditaCmd = "$DITA_OT_HOME\bin\dita.bat"

& $ditaCmd `
    --input="$INPUT_MAP" `
    --format=markdown `
    --output="$OUTPUT_DIR" `
    --args.rellinks=none `
    2>&1 | Tee-Object -Variable output

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nTransformation completed successfully!" -ForegroundColor Green
    Write-Host "Output saved to: $OUTPUT_DIR" -ForegroundColor Cyan
    $fileCount = (Get-ChildItem -Path $OUTPUT_DIR -Recurse -Filter "*.md" -ErrorAction SilentlyContinue | Measure-Object).Count
    Write-Host "Generated $fileCount markdown files`n" -ForegroundColor Cyan
} else {
    Write-Host "`nTransformation failed. Trying direct file processing instead..." -ForegroundColor Yellow
    exit 1
}
