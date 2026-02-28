FROM python:3.12-slim-bookworm

WORKDIR /app

# Install system dependencies (git needed by some pip packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies (extract from pyproject.toml, don't build the package)
COPY pyproject.toml .
RUN pip install --no-cache-dir $(python3 -c "\
import tomllib; \
deps = tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']; \
print(' '.join(deps))")

# Copy agent source
COPY src/agent/ /app/src/agent/

ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "agent.main:app", "--host", "0.0.0.0", "--port", "8000"]
