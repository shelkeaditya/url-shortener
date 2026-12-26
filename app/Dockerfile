FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py index.html ./
USER 10001
EXPOSE 8080
# One worker so all metrics are counted in one process.
# Hosts such as Render choose the port through $PORT.
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 1 --threads 8 --no-control-socket app:app"]
