#!/bin/bash

# Run the installation via Makefile to ensure everything is set up
make install

# Define the config file path
CONFIG_FILE="$HOME/.ai_sec/config.yaml"
SRC_CONFIG_FILE="/app/src/ai_sec/resources/config.yaml"

# Check if the config file exists, and copy it if missing
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Configuration file not found. Setting up the default configuration..."
    mkdir -p "$(dirname "$CONFIG_FILE")"
    cp "$SRC_CONFIG_FILE" "$CONFIG_FILE"
    echo "Default configuration file copied to $CONFIG_FILE"
fi

# Check if the INFRA_DIR environment variable is set
if [ -z "$INFRA_DIR" ]; then
    echo "Error: INFRA_DIR environment variable not set."
    exit 1
fi

# Verify that the specified directory exists
if [ ! -d "$INFRA_DIR" ]; then
    echo "Error: Specified directory '$INFRA_DIR' does not exist. Please check the INFRA_DIR path."
    exit 1
fi

# Run the AI Sec app if the directory exists
echo "Starting AI Sec app in directory: $INFRA_DIR"
exec poetry run ai_sec run "$INFRA_DIR" --config config/config.yaml --host 0.0.0.0 --port 8050