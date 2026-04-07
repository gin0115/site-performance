#!/bin/bash
cd "$(dirname "$0")"

echo "Creating virtual environment..."
python3 -m venv venv

echo "Activating environment..."
source venv/bin/activate

echo "Installing dependencies..."
pip install -r requirements.txt

# Create .env from example if it doesn't exist
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "  Created .env from .env.example"
    echo "  Add your PSI_API_KEY to .env"
fi

echo ""
echo "========================================="
echo " Setup complete!"
echo "========================================="
echo ""
echo " Activate with:  source venv/bin/activate"
echo ""
echo " Interactive mode (TUI):"
echo "   python -m perf_stats"
echo ""
echo " CLI mode:"
echo "   python -m perf_stats https://example.com"
echo "   python -m perf_stats https://site1.com https://site2.com"
echo "   python -m perf_stats https://example.com --runs 3 --delay 10"
echo "   python -m perf_stats https://example.com -v mobile -v desktop"
echo "   python -m perf_stats https://example.com --skip-lighthouse"
echo ""
echo " API Key:"
echo "   Add your key to .env:  PSI_API_KEY=your_key_here"
echo "   Or pass it directly:   --key YOUR_KEY"
echo "   Get a free key at:"
echo "   https://console.cloud.google.com/apis/credentials"
echo "   (Enable 'PageSpeed Insights API' in your project)"
echo ""
echo " Reports saved to: reports/ (markdown + JSON)"
echo "========================================="
