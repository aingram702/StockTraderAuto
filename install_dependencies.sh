#!/bin/bash
# Installation script for Stock Trading Platform dependencies
# Uses system packages where available, then pip --user for remaining packages

set -e  # Exit on error

echo "============================================================"
echo "Stock Trading Platform - Dependency Installation"
echo "============================================================"
echo ""

# Check if running with sufficient privileges for apt
if ! sudo -n true 2>/dev/null; then
    echo "⚠️  This script needs sudo access for apt install."
    echo "You may be prompted for your password."
    echo ""
fi

# Step 1: Install system packages
echo "Step 1: Installing system packages via apt..."
echo "------------------------------------------------------------"

sudo apt update -qq

# Core Python packages available via apt
PACKAGES=(
    "python3-tk"           # Tkinter for GUI
    "python3-pil"          # Pillow for images
    "python3-pandas"       # Pandas for data
    "python3-numpy"        # NumPy for numerical operations
    "python3-matplotlib"   # Matplotlib for charts
    "python3-cryptography" # Cryptography library
)

for pkg in "${PACKAGES[@]}"; do
    if dpkg -l | grep -q "^ii  $pkg "; then
        echo "  ✓ $pkg already installed"
    else
        echo "  → Installing $pkg..."
        sudo apt install -y "$pkg" > /dev/null 2>&1 && echo "  ✓ $pkg installed" || echo "  ✗ Failed to install $pkg"
    fi
done

echo ""

# Step 2: Install packages not available via apt using pip --user
echo "Step 2: Installing Python packages via pip (user mode)..."
echo "------------------------------------------------------------"

# Packages not available via apt or need specific versions
PIP_PACKAGES=(
    "customtkinter"
    "yfinance"
    "ta"
    "mplfinance"
    "alpaca-trade-api"
)

for pkg in "${PIP_PACKAGES[@]}"; do
    echo "  → Installing $pkg..."
    python3 -m pip install --user "$pkg" --quiet --no-warn-script-location && \
        echo "  ✓ $pkg installed" || \
        echo "  ✗ Failed to install $pkg (you may need to install manually)"
done

echo ""
echo "============================================================"
echo "Installation Complete!"
echo "============================================================"
echo ""

# Verify installation
echo "Verifying installation..."
python3 test_modules.py

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ All dependencies installed successfully!"
    echo ""
    echo "You can now run the trading platform:"
    echo "  python3 trading_platform.py"
else
    echo ""
    echo "⚠️  Some modules may not have installed correctly."
    echo "Please review the errors above."
fi
