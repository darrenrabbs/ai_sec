#!/bin/bash

# Run the installation via Makefile to ensure everything is set up
make install

# Ensure the configuration file is set up if missing
CONFIG_FILE="$HOME/.ai_sec/config.yaml"

# Check if the config directory and file exist, if not create/copy it
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Configuration file not found. Setting up the default configuration..."
    mkdir -p "$(dirname "$CONFIG_FILE")"
    cp /app/src/ai_sec/resources/config.yaml "$CONFIG_FILE"
    echo "Default configuration file copied to $CONFIG_FILE"
fi

# Run the AI Sec app if a directory is provided; otherwise, start a shell for debugging
if [ -n "$1" ]; then
    echo "Starting AI Sec app in directory: $1"
    exec poetry run ai_sec run "$1" --host 0.0.0.0 --port 8050
else
    echo "No directory specified. Starting a shell session for debugging."
    exec /bin/bash
fi