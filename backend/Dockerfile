# Build from the repository root:  docker build -f backend/Dockerfile -t model-router-bench .
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY data data
COPY results results
EXPOSE 8000
CMD ["uvicorn", "routerbench.api:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
