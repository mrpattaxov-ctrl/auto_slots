FROM python:3.12-slim

# psycopg (PostgreSQL) uchun tizim kutubxonalari
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Loglar darhol ko'rinsin (buferlanmasin) — `docker compose logs -f` uchun.
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data

EXPOSE 8000

# Standart: API (gunicorn). Worker container `command`ni override qiladi
# (python worker.py). SellerHub Dockerfile bilan bir uslub.
CMD ["gunicorn", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "2", \
     "--threads", "8", \
     "--timeout", "120", \
     "api_server:app"]
