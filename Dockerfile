# Stage 1: Builder
FROM python:3.9-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .

# Install CPU-only PyTorch first to reduce final image size, then install requirements
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Pre-download the Hugging Face model so it's baked into the image
ENV HF_HOME=/opt/huggingface
RUN python -c "from transformers import pipeline; pipeline('sentiment-analysis', model='distilbert-base-uncased-finetuned-sst-2-english')"

# Stage 2: Production
FROM python:3.9-slim AS runner

WORKDIR /app

# Copy virtual environment and huggingface cache
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /opt/huggingface /opt/huggingface

# Set environment variables
ENV PATH="/opt/venv/bin:$PATH" \
    HF_HOME=/opt/huggingface \
    PYTHONUNBUFFERED=1

# Copy source code and test suite for verification
COPY src/ /app/src/
COPY tests/ /app/tests/

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
