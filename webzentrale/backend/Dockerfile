FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.lock /app/requirements.lock
RUN pip install -r requirements.lock
COPY pyproject.toml alembic.ini /app/
COPY elena /app/elena
COPY migrations /app/migrations
RUN pip install --no-deps . && useradd --uid 10001 --gid 0 --no-create-home elena
USER 10001:0
CMD ["uvicorn", "elena.api:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
