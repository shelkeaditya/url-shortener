FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER 10001
EXPOSE 8080
# One worker, because links are stored in memory and workers don't share it.
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--no-control-socket", "app:app"]
