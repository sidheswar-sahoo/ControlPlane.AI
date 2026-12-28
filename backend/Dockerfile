FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY data_science/ data_science/
COPY data/ data/
COPY artifacts/ artifacts/

# Train/generate artifacts at build time if they aren't already present, so
# the container is runnable standalone. (If artifacts/ was copied in with
# pre-trained models, this is a fast no-op check left to the entrypoint
# script below instead of re-running training unconditionally.)
COPY backend/docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
