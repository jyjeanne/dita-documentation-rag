#!/bin/bash
# DITA to Markdown transformation script

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Configuration
DITA_OT_HOME="${DITA_OT_HOME:-/opt/dita-ot-4.1.2}"
INPUT_MAP="${DITA_SOURCE_DIR}/maps/main.ditamap"
OUTPUT_DIR="${OUTPUT_DIR}/markdown"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Starting DITA to Markdown transformation${NC}"
echo "=================================="
echo "DITA-OT Home: $DITA_OT_HOME"
echo "Input Map: $INPUT_MAP"
echo "Output Dir: $OUTPUT_DIR"
echo "=================================="

# Validate DITA-OT installation
if [ ! -d "$DITA_OT_HOME" ]; then
    echo -e "${RED}❌ Error: DITA-OT not found at $DITA_OT_HOME${NC}"
    echo "Please install DITA-OT or update DITA_OT_HOME in .env"
    exit 1
fi

# Validate input map
if [ ! -f "$INPUT_MAP" ]; then
    echo -e "${RED}❌ Error: Input map not found at $INPUT_MAP${NC}"
    exit 1
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Run DITA-OT transformation
echo -e "${YELLOW}📝 Running DITA-OT transformation...${NC}"

"$DITA_OT_HOME/bin/dita" \
  --input="$INPUT_MAP" \
  --format=markdown \
  --output="$OUTPUT_DIR" \
  --args.rellinks=none

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Transformation completed successfully!${NC}"
    echo "Output saved to: $OUTPUT_DIR"
else
    echo -e "${RED}❌ Transformation failed${NC}"
    exit 1
fi
