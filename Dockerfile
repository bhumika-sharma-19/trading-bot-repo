FROM python:3.9-slim

WORKDIR /app

COPY . .

# Upgrade pip first (IMPORTANT FIX)
RUN pip install --upgrade pip

RUN pip install --no-cache-dir -r requirements.txt

CMD ["python", "run.py", "--input", "data.csv", "--config", "config.yaml", "--output", "metrics.json", "--log-file", "run.log"]