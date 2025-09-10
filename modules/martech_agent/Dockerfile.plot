FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt ./
RUN apt-get update && apt-get install -y libexpat1
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        # headless Chromium (✔ Kaleido works)
        chromium \
        # fonts so charts don’t look weird
        fonts-dejavu-core fonts-freefont-ttf libfreetype6 && \
    rm -rf /var/lib/apt/lists/*
RUN pip install -r requirements.txt
RUN pip install --no-cache-dir fastapi uvicorn pandas plotly kaleido
COPY plot_generation.py .
COPY plot_generation_app.py .
CMD ["uvicorn", "plot_generation_app:app", "--host", "0.0.0.0", "--port", "8020"]