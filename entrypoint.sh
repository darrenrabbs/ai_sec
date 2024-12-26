#!/bin/bash

# Default values for host and port
DEFAULT_HOST="0.0.0.0"
DEFAULT_PORT="8050"

# Read environment variables or use defaults
HOST=${HOST:-$DEFAULT_HOST}
PORT=${PORT:-$DEFAULT_PORT}

# Ensure the AI Sec configuration is set up
CONFIG_FILE="$HOME/.ai_sec/config.yaml"
SRC_CONFIG_FILE="/app/config/config.yaml"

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

# Optionally handle additional flags
AI_SEC_FLAGS=""
if [ "$AI_SEC_NO_DASH" == "true" ]; then
    AI_SEC_FLAGS="$AI_SEC_FLAGS --no-dash"
fi
if [ "$AI_SEC_DEBUG" == "true" ]; then
    AI_SEC_FLAGS="$AI_SEC_FLAGS --debug"
fi

# Run the AI Sec app with the specified configuration
echo "Starting AI Sec app in directory: $INFRA_DIR with flags: $AI_SEC_FLAGS"
exec ai_sec run "$INFRA_DIR" --config "$CONFIG_FILE" --host "$HOST" --port "$PORT" $AI_SEC_FLAGS