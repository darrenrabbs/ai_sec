# ai_sec with Trivy and TFLint. Build the wheel first (`uv build`); the image installs that wheel.
# Add Checkov with: docker build --build-arg CHECKOV=1 .
FROM aquasec/trivy:0.77.0 AS trivy
FROM ghcr.io/terraform-linters/tflint:v0.66.0 AS tflint

FROM python:3.12-slim
LABEL org.opencontainers.image.source=https://github.com/darrenrabbs/ai_sec
ARG CHECKOV=""
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 PIP_ROOT_USER_ACTION=ignore
COPY --from=trivy /usr/local/bin/trivy /usr/local/bin/trivy
COPY --from=tflint /usr/local/bin/tflint /usr/local/bin/tflint
COPY licenses/ /usr/share/licenses/
COPY dist/*.whl /tmp/
RUN pip install /tmp/*.whl ${CHECKOV:+checkov} && rm /tmp/*.whl
# Run as an unprivileged user. HOME is /tmp so the scanners can keep their caches with any --user.
ENV HOME=/tmp
USER 65532:65532
WORKDIR /work
ENTRYPOINT ["ai_sec"]
