FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
COPY services/api/requirements.lock /app/requirements.lock
RUN pip install --no-cache-dir -r requirements.lock
COPY services/api /app/services/api
RUN useradd --uid 10001 --create-home lattice
USER 10001
ENV PORT=8080
ENV PYTHONPATH=/app/services/api/src
CMD ["sh", "-c", "exec uvicorn lattice.app:create_app --factory --host 0.0.0.0 --port ${PORT} --no-access-log --no-proxy-headers"]
