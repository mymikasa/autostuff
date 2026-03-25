FROM python:3.12-slim

WORKDIR /app

# System deps for git operations and security scanners
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Install optional security scanners
RUN pip install --no-cache-dir bandit || true

COPY . .

EXPOSE 9898

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9898"]
