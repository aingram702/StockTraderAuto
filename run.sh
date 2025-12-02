#!/bin/bash
# Launcher script for Stock Trading Platform
# Ensures correct Python 3.13 and environment variables

# Filter out Python 3.11 paths and add Python 3.13 user site-packages
export PYTHONPATH="${HOME}/.local/lib/python3.13/site-packages:/usr/lib/python3/dist-packages:/usr/lib/python3.13:/usr/lib/python3.13/lib-dynload"

# Ensure user site-packages is enabled
export PYTHONNOUSERSITE=0

# Explicitly use Python 3.13
exec /usr/bin/python3.13 trading_platform.py "$@"
