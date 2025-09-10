FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy code
COPY . /app
ENV PYTHONPATH=/app

# default cmd (can be overridden by compose)
CMD ["uvicorn", "customer_segment_app:app", "--host", "0.0.0.0", "--port", "8000"]
