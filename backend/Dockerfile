FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY data ./data
RUN mkdir -p artifacts
RUN python scripts/generate_demo_data.py --output /app/data/customers.csv
RUN python scripts/train_models.py --data /app/data/customers.csv --model-dir /app/artifacts
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
