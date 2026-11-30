FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY packages/bangladesh-schema /tmp/schema
COPY packages/bangladesh-data /tmp/data
COPY packages/bangladesh-search /tmp/search
COPY packages/bangladesh-api /tmp/api
RUN pip install --no-cache-dir /tmp/schema /tmp/data /tmp/search /tmp/api && rm -rf /tmp/schema /tmp/data /tmp/search /tmp/api
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "bangladesh_api.app:app", "--host", "0.0.0.0", "--port", "8000"]
