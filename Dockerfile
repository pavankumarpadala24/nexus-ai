ARG PYTHON_IMAGE=python:3.15.2-slim-trixie
FROM ${PYTHON_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 HF_HOME=/home/nexus/.cache/huggingface HF_HUB_DISABLE_TELEMETRY=1
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev postgresql-client build-essential ca-certificates && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 nexus && useradd --uid 10001 --gid nexus --create-home nexus \
    && mkdir -p /home/nexus/.cache/huggingface /app && chown -R nexus:nexus /home/nexus /app
WORKDIR /app
COPY requirements.txt .
# Install CPU-only PyTorch for Docker
RUN python -m pip install --no-cache-dir --no-deps torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
RUN printf 'torch==2.15.0+cpu\n' > /tmp/torch-constraints.txt && python -m pip install --no-cache-dir -r requirements.txt -c /tmp/torch-constraints.txt

# Validate dependencies and CPU-only PyTorch
RUN python -m pip check
RUN python -c "import torch; print(torch.__version__); assert torch.version.cuda is None"
COPY --chown=nexus:nexus src/ src/
COPY --chown=nexus:nexus data/ data/
COPY --chown=nexus:nexus frontend/ frontend/
COPY --chown=nexus:nexus scripts/ scripts/
COPY --chown=nexus:nexus evaluation/ evaluation/
COPY --chown=nexus:nexus tests/ tests/
USER nexus
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "src.api.dashboard_app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
