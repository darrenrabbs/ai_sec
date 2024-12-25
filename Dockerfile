# Use a slim Python 3.10 image as the base
FROM python:3.10-slim

# Install necessary packages for downloading and extracting files
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    bash \
    tar \
    unzip \
    make \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry and add it to the PATH
RUN curl -sSL https://install.python-poetry.org | python3 - && \
    ln -s /root/.local/bin/poetry /usr/local/bin/poetry

# Set up working directory
WORKDIR /app

# Copy Makefile, pyproject.toml, and poetry.lock for dependency installation
COPY Makefile pyproject.toml poetry.lock ./
RUN poetry install --no-root --with dev  # Install all dependencies without building the package

# Install tfsec
RUN curl -L -o tfsec.tar.gz https://github.com/aquasecurity/tfsec/releases/download/v1.28.11/tfsec_1.28.11_linux_amd64.tar.gz && \
    tar -xzf tfsec.tar.gz -C /usr/local/bin && \
    rm tfsec.tar.gz

# Install tflint
RUN curl -L "$(curl -s https://api.github.com/repos/terraform-linters/tflint/releases/latest | grep -o -E "https://[^\"]*linux_amd64.zip")" -o tflint.zip && \
    unzip tflint.zip -d /usr/local/bin && \
    chmod +x /usr/local/bin/tflint && \
    rm tflint.zip

# Copy the application code and entrypoint script
COPY . .
COPY src/ai_sec/resources/config.yaml /app/config/config.yaml
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Set the entrypoint script
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

# Expose the port for local testing
EXPOSE 8050