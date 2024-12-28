# Build Stage for Linter Tools
FROM python:3.10-slim as builder

# Install necessary build tools for linters
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# Install tfsec
RUN curl -L -o tfsec.tar.gz https://github.com/aquasecurity/tfsec/releases/download/v1.28.11/tfsec_1.28.11_linux_amd64.tar.gz && \
    tar -xzf tfsec.tar.gz && \
    mv tfsec /usr/local/bin/ && \
    rm tfsec.tar.gz

# Install tflint
RUN curl -L "$(curl -s https://api.github.com/repos/terraform-linters/tflint/releases/latest | grep -o -E "https://[^\"]*linux_amd64.zip")" -o tflint.zip && \
    unzip tflint.zip -d /usr/local/bin && \
    chmod +x /usr/local/bin/tflint && \
    rm tflint.zip

# Final Stage for Production
FROM python:3.10-slim

# Install runtime dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy linter binaries from the build stage
COPY --from=builder /usr/local/bin/tfsec /usr/local/bin/
COPY --from=builder /usr/local/bin/tflint /usr/local/bin/

# Install Python dependencies
RUN pip install --no-cache-dir ai_sec==0.0.7

# Set up working directory
WORKDIR /app

# Copy the application code and entrypoint script
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
COPY config/config.yaml /app/config/config.yaml
RUN chmod +x /usr/local/bin/entrypoint.sh

# Entrypoint and ports
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
EXPOSE 8050