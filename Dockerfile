# Backend: Agno AgentOS movie-recommendation server
FROM python:3.12-slim

# Keep Python lean and unbuffered for clean container logs
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install deps first so this layer caches unless requirements change
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt \
    && pip install "uvicorn[standard]"

# App code. The SQLite memory DB lives on a mounted volume (see compose),
# so we intentionally do NOT copy workbench.db into the image.
COPY workbench.py sorting_hat.py ./

EXPOSE 7777

# Production server: no --reload. workbench:app is the FastAPI app from AgentOS.
CMD ["uvicorn", "workbench:app", "--host", "0.0.0.0", "--port", "7777"]
