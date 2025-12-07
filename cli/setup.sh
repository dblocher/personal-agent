#!/bin/bash
# Setup script for Personal Assistant Agent CLI

set -e

echo "Setting up Personal Assistant Agent CLI..."

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
else
    echo "Virtual environment already exists."
fi

# Activate and install dependencies
echo "Installing dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "✓ Setup complete!"
echo ""
echo "To use the CLI:"
echo "  1. Activate the virtual environment:"
echo "     source venv/bin/activate"
echo ""
echo "  2. Configure the CLI:"
echo "     python agent_cli.py configure"
echo ""
echo "  3. Test the connection:"
echo "     python agent_cli.py test"
echo ""
echo "  4. Start chatting:"
echo "     python agent_cli.py chat"
echo ""
