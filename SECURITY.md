# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately, through GitHub's
[Report a vulnerability](https://github.com/darrenrabbs/ai_sec/security/advisories/new)
form (private vulnerability reporting), not in a public issue.

## Supported versions

Only the latest release gets fixes.

## Third-party scanners

ai_sec runs Trivy, Checkov and TFLint, and the container image bundles Trivy and
TFLint. Report vulnerabilities in those tools to their own projects:

- [Trivy](https://github.com/aquasecurity/trivy/security)
- [Checkov](https://github.com/bridgecrewio/checkov/security)
- [TFLint](https://github.com/terraform-linters/tflint/security)
