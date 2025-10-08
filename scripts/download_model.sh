#!/bin/bash
# Script to download LLM model

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}📥 Downloading LLM Model${NC}"
echo "=================================="

# Create models directory
mkdir -p models

# Check if huggingface-cli is installed
if ! command -v huggingface-cli &> /dev/null; then
    echo -e "${YELLOW}Installing huggingface-hub...${NC}"
    pip install huggingface-hub
fi

# Download Mistral 7B Instruct (recommended model)
echo -e "${YELLOW}Downloading Mistral 7B Instruct Q5_K_M (~5.1 GB)...${NC}"
echo "This may take several minutes depending on your connection."
echo ""

huggingface-cli download TheBloke/Mistral-7B-Instruct-v0.2-GGUF \
  mistral-7b-instruct-v0.2.Q5_K_M.gguf \
  --local-dir ./models \
  --local-dir-use-symlinks False

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Model downloaded successfully!${NC}"
    echo "Model saved to: ./models/mistral-7b-instruct-v0.2.Q5_K_M.gguf"
else
    echo -e "${RED}❌ Download failed${NC}"
    exit 1
fi
