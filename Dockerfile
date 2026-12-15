FROM python:3.12-slim
RUN useradd -m -u 1000 app
WORKDIR /home/app/service
ENV HOME=/home/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=7860
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
USER app
COPY --chown=app:app askabhi/ ./askabhi/
COPY --chown=app:app knowledge_base/ ./knowledge_base/
RUN python -m askabhi.ingest --check
EXPOSE 7860
CMD ["sh", "-c", "exec python -m uvicorn askabhi.api:app --host 0.0.0.0 --port $PORT --no-access-log"]