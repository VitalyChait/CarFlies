#!/bin/bash

# Define virtual environment directory
VENV_DIR="venv"

echo "--- Coral Dev Board Mini Connection Setup ---"

# 1. Check/Create Virtual Environment
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment in ./$VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    if [ $? -ne 0 ]; then
        echo "Error: Failed to create virtual environment. Ensure python3-venv is installed."
        exit 1
    fi
else
    echo "Virtual environment found."
fi

# 2. Activate Virtual Environment
echo "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

# 3. Upgrade pip (optional but good practice)
pip install --upgrade pip > /dev/null 2>&1

# 4. Install Dependencies
if [ -f "requirements.txt" ]; then
    echo "Installing dependencies from requirements.txt..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install dependencies."
        deactivate
        exit 1
    fi
else
    echo "Error: requirements.txt not found!"
    deactivate
    exit 1
fi

# 5. Run the Example Script
echo "Running connection script..."
echo "-----------------------------------"
python3 example_usage.py

# 6. Cleanup
deactivate
echo "-----------------------------------"
echo "Done."

