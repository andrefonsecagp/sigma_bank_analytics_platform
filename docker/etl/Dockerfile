# Imagem do pipeline ETL (Elemento 2).
# Construída a partir da raiz do repositório:
#   docker build -f docker/etl/Dockerfile -t sigma-etl .
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY sql/ sql/
COPY tests/ tests/

# Por omissão corre o pipeline com a data do dia.
# Outros comandos: python -m src.ingestion.source_db init
#                  python -m src.pipeline --as-of 2026-12-10
CMD ["python", "-m", "src.pipeline"]
