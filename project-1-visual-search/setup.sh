#!/bin/bash

echo "Visual Memory Search - Quick Setup"
echo "=================================="
echo ""
echo "Choose your setup:"
echo "1) Cloud Version (GPT-4 Vision + ChromaDB) - Best accuracy, requires OpenAI API"
echo "2) Local Version (Tesseract + CLIP) - No API needed, runs offline"
echo ""
read -p "Enter choice (1 or 2): " choice

if [ "$choice" = "1" ]; then
    echo "Installing cloud version dependencies..."
    pip install -r requirements.txt
    
    echo ""
    echo "Setting up environment..."
    if [ ! -f .env ]; then
        cp .env.example .env
        echo "Please edit .env and add your OpenAI API key"
    fi
    
    echo ""
    echo "✅ Setup complete! Usage:"
    echo "  python visual_memory.py index /path/to/screenshots"
    echo "  python visual_memory.py search 'your query'"
    
elif [ "$choice" = "2" ]; then
    echo "Installing local version dependencies..."
    
    # Check for Tesseract
    if ! command -v tesseract &> /dev/null; then
        echo "Installing Tesseract OCR..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew install tesseract
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            sudo apt-get update && sudo apt-get install tesseract-ocr
        else
            echo "Please install Tesseract manually: https://github.com/tesseract-ocr/tesseract"
        fi
    fi
    
    pip install -r requirements_local.txt
    
    echo ""
    echo "✅ Setup complete! Usage:"
    echo "  python visual_memory_local.py index /path/to/screenshots"
    echo "  python visual_memory_local.py search 'your query'"
    
else
    echo "Invalid choice. Please run again and select 1 or 2."
    exit 1
fi