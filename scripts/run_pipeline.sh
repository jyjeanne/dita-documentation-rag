#!/bin/bash
# Complete DITA to RAG pipeline script

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   DITA → RAG Complete Pipeline        ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Step 1: DITA-OT Transformation
echo -e "${GREEN}📝 Step 1: DITA-OT Transformation${NC}"
echo "-----------------------------------"
if [ -f scripts/dita-to-markdown.sh ]; then
    bash scripts/dita-to-markdown.sh
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ DITA transformation completed${NC}"
    else
        echo -e "${RED}❌ DITA transformation failed${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}⚠️  Skipping DITA transformation (script not found)${NC}"
fi
echo ""

# Step 2: Document Processing
echo -e "${GREEN}⚙️  Step 2: Document Processing & Chunking${NC}"
echo "-----------------------------------"
python src/document_processor.py
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Document processing completed${NC}"
else
    echo -e "${RED}❌ Document processing failed${NC}"
    exit 1
fi
echo ""

# Step 3: Index Building
echo -e "${GREEN}🔨 Step 3: Building Vector Index${NC}"
echo "-----------------------------------"
python src/index_builder.py
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Vector index created${NC}"
else
    echo -e "${RED}❌ Index building failed${NC}"
    exit 1
fi
echo ""

# Success
echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   ✅ Pipeline Completed Successfully! ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""
echo -e "${GREEN}You can now query your documentation with:${NC}"
echo -e "  ${YELLOW}python src/rag_system.py${NC}"
echo ""
