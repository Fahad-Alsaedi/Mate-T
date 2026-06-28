FROM python:3.11-slim

WORKDIR /app

COPY requirements-docker.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY mate.py .

ENV DATA_DIR=/app/data
RUN mkdir -p /app/data

CMD ["python", "mate.py"]
