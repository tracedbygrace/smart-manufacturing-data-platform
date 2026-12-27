FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api ./api
COPY contracts ./contracts
COPY simulator ./simulator
COPY tests ./tests
COPY scripts ./scripts
COPY database ./database
COPY grafana ./grafana
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
