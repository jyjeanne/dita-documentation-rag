# DITA to Markdown transformation script for Windows
# PowerShell version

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

# Use the bookmap file
$INPUT_MAP = "$DITA_SOURCE_DIR\map-bookmap-training-dita-standard.bookmap"

Write-Host "Configuration:" -ForegroundColor Cyan
Write-Host "  DITA-OT Home: $DITA_OT_HOME"
Write-Host "  DITA Source: $DITA_SOURCE_DIR"
Write-Host "  Input Map: $INPUT_MAP"
Write-Host "  Output Dir: $OUTPUT_DIR`n"

# Validate DITA-OT installation
if (-not (Test-Path $DITA_OT_HOME)) {
    Write-Host "Error: DITA-OT not found at $DITA_OT_HOME" -ForegroundColor Red
    Write-Host "Please install DITA-OT or update DITA_OT_HOME in .env" -ForegroundColor Yellow
    exit 1
}

# Validate input map
if (-not (Test-Path $INPUT_MAP)) {
    Write-Host "Error: Input map not found at $INPUT_MAP" -ForegroundColor Red
    Write-Host "Available maps in source directory:" -ForegroundColor Yellow
    Get-ChildItem "$DITA_SOURCE_DIR\*.ditamap", "$DITA_SOURCE_DIR\*.bookmap"
    exit 1
}

# Create output directory
New-Item -ItemType Directory -Force -Path $OUTPUT_DIR | Out-Null

# Run DITA-OT transformation
Write-Host "Running DITA-OT transformation..." -ForegroundColor Yellow
Write-Host "(This may take a few minutes)`n"

$ditaCmd = "$DITA_OT_HOME\bin\dita.bat"

# Check if dita command exists
if (-not (Test-Path $ditaCmd)) {
    $ditaCmd = "$DITA_OT_HOME\bin\dita"
}

& $ditaCmd `
    --input="$INPUT_MAP" `
    --format=markdown `
    --output="$OUTPUT_DIR" `
    --args.rellinks=none `
    --verbose

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nTransformation completed successfully!" -ForegroundColor Green
    Write-Host "Output saved to: $OUTPUT_DIR" -ForegroundColor Cyan

    # Show statistics
    $fileCount = (Get-ChildItem -Path $OUTPUT_DIR -Recurse -Filter "*.md" | Measure-Object).Count
    Write-Host "Generated $fileCount markdown files`n" -ForegroundColor Cyan
} else {
    Write-Host "`nTransformation failed with exit code: $LASTEXITCODE" -ForegroundColor Red
    exit 1
}
