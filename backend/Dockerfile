FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/app backend/app
COPY data/skills data/skills
USER 65534
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8100","--no-access-log"]
