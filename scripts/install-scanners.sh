#!/usr/bin/env bash
# Install Trivy, Checkov and TFLint for ai_sec.
# macOS: Homebrew. Linux: Trivy's and TFLint's official installers at the versions CI uses,
# into /usr/local/bin (or $BIN), and Checkov with pipx.
set -euo pipefail
TRIVY=0.77.0 TFLINT=0.66.0

if [ "$(uname -s)" = Darwin ]; then
  brew install trivy checkov
  brew install --cask terraform-linters/tap/tflint
  exit
fi

bin=${BIN:-/usr/local/bin}
sudo=$([ -w "$bin" ] || echo sudo)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
case $(uname -m) in x86_64) arch=amd64 ;; aarch64 | arm64) arch=arm64 ;; *) arch=$(uname -m) ;; esac

curl -sfL "https://raw.githubusercontent.com/aquasecurity/trivy/v$TRIVY/contrib/install.sh" | $sudo sh -s -- -b "$bin" "v$TRIVY"
curl -sfLo "$tmp/tflint.zip" "https://github.com/terraform-linters/tflint/releases/download/v$TFLINT/tflint_linux_$arch.zip"
$sudo unzip -oq -d "$bin" "$tmp/tflint.zip" tflint
pipx install checkov

"$bin/trivy" --version | head -1
"$bin/tflint" --version | head -1
checkov --version
