#!/bin/bash

echo "🚀 Setting up Knowledge Graph Builder..."

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

echo "✅ Setup complete!"
echo "📝 Please configure your .env file with:"
echo "   - OpenAI API key"
echo "   - Neo4j AuraDB credentials"
echo ""
echo "To run the app: ./run.sh"