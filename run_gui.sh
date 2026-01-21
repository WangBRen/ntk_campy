#!/bin/bash
# CamPy GUI Launcher Script
# 
# This script launches the CamPy GUI application with the correct Python version.
# PyQt6 requires Python 3.8 or higher.

echo "=================================================="
echo "  CamPy Multi-Camera Recording System - GUI"
echo "=================================================="
echo ""

# Check if Python 3.8+ is available
if command -v python3.8 &> /dev/null; then
    PYTHON_CMD="python3.8"
elif command -v python3.9 &> /dev/null; then
    PYTHON_CMD="python3.9"
elif command -v python3.10 &> /dev/null; then
    PYTHON_CMD="python3.10"
elif command -v python3.11 &> /dev/null; then
    PYTHON_CMD="python3.11"
elif command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
else
    echo "ERROR: Python 3.8 or higher is required for the GUI"
    echo "Please install Python 3.8+ and try again."
    exit 1
fi

echo "Using: $PYTHON_CMD"
$PYTHON_CMD --version
echo ""

# Check if PyQt6 is installed
if ! $PYTHON_CMD -c "import PyQt6" 2>/dev/null; then
    echo "PyQt6 not found. Installing..."
    $PYTHON_CMD -m pip install PyQt6
fi

# Check if display is available
if [ -z "$DISPLAY" ]; then
    echo "WARNING: No display detected (DISPLAY variable not set)"
    echo "This script must be run in a graphical environment."
    echo ""
    echo "If you're using:"
    echo "  - Linux Desktop: Make sure you're in a graphical session"
    echo "  - SSH: Use 'ssh -X' for X11 forwarding"
    echo "  - WSL2: Install and configure an X server (VcXsrv, Xming, etc.)"
    echo ""
    exit 1
fi

# Check and increase file descriptor limit for multi-camera support
CURRENT_LIMIT=$(ulimit -n)
RECOMMENDED_LIMIT=4096

if [ "$CURRENT_LIMIT" -lt "$RECOMMENDED_LIMIT" ]; then
    echo "Current file descriptor limit: $CURRENT_LIMIT"
    echo "Increasing file descriptor limit to $RECOMMENDED_LIMIT for multi-camera support..."
    ulimit -n $RECOMMENDED_LIMIT 2>/dev/null
    
    # Check if the increase was successful
    NEW_LIMIT=$(ulimit -n)
    if [ "$NEW_LIMIT" -lt "$RECOMMENDED_LIMIT" ]; then
        echo "WARNING: Could not increase file descriptor limit to $RECOMMENDED_LIMIT (current: $NEW_LIMIT)"
        echo "You may experience issues connecting more than 4 cameras."
        echo ""
        echo "To fix this permanently, add the following lines to /etc/security/limits.conf:"
        echo "  $USER soft nofile 4096"
        echo "  $USER hard nofile 8192"
        echo "Then log out and log back in."
        echo ""
    else
        echo "File descriptor limit increased to $NEW_LIMIT"
    fi
    echo ""
fi

# Launch the GUI
echo "Launching CamPy GUI..."
echo ""
$PYTHON_CMD -m campy.gui.app "$@"

