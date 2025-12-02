# Quick Start Guide - Stock Trading Platform

## The Issue

If you're seeing `ModuleNotFoundError: No module named 'customtkinter'`, this is due to Python path configuration in your shell environment.

## Solutions (Try in Order)

### Solution 1: Use the Launcher Script (Easiest)

```bash
cd /home/taj702/Software/StockTrader
./run.sh
```

This script sets up the correct environment and launches the application.

---

### Solution 2: Run with Python Module Flag

```bash
cd /home/taj702/Software/StockTrader
python3 -m trading_platform
```

However, you'll need to rename the main entry point for this to work.

---

### Solution 3: Set PYTHONPATH

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
export PYTHONPATH="${HOME}/.local/lib/python3.13/site-packages:${PYTHONPATH}"
```

Then reload your shell:
```bash
source ~/.bashrc  # or source ~/.zshrc
```

And run normally:
```bash
python3 trading_platform.py
```

---

### Solution 4: Install with --break-system-packages

```bash
pip install --break-system-packages customtkinter
```

Then run:
```bash
python3 trading_platform.py
```

---

## Verification

To verify customtkinter is accessible:

```bash
python3 -c "import customtkinter; print('✓ customtkinter found')"
```

If this works but `python3 trading_platform.py` doesn't, use **Solution 1** (the run.sh script).

---

## What's Happening

The modules are installed in `/home/taj702/.local/lib/python3.13/site-packages/` (user site-packages), but your shell environment may not be including this path when you run Python scripts directly. The launcher script (`run.sh`) fixes this by explicitly setting the PYTHONPATH.
