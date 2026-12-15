FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY bot.py .
RUN useradd --create-home vera && mkdir -p /app/data && chown vera /app/data
USER vera
ENV PORT=8080
EXPOSE 8080
CMD ["sh", "-c", "uvicorn bot:app --host 0.0.0.0 --port ${PORT:-8080} --no-access-log"]
