"""Extração da origem e carga da staging (Elemento 2).

Origem (só leitura) --extração completa--> pandas --COPY--> stg.stg_<tabela>

Regras:
* Extração COMPLETA em cada execução (enunciado 4.1: é suficiente). É ela
  que permite detetar remoções na origem: o que está no data warehouse e
  já não está na staging foi apagado na origem.
* Cópia 1:1: mesmas colunas e valores. Não há limpeza nem regras de
  negócio aqui; só se acrescentam _batch_id e _extracted_at (linhagem).
* As quatro tabelas são substituídas numa só transação (TRUNCATE + COPY):
  se alguma falhar, a staging fica como estava (nunca meio carregada).
* No fim confirma-se que cada tabela de staging tem tantas linhas como as
  extraídas da origem.
"""
from __future__ import annotations

import io
from datetime import datetime, timezone

import pandas as pd

from src.config import TABLES


def extract(source_engine) -> dict[str, pd.DataFrame]:
    """Lê as tabelas da origem (colunas explícitas, nunca SELECT *)."""
    frames = {}
    with source_engine.connect() as conn:
        for table, spec in TABLES.items():
            cols = ", ".join(spec["columns"])
            frames[table] = pd.read_sql(
                f"SELECT {cols} FROM {table} ORDER BY {spec['pk']}", conn, coerce_float=False
            )
    return frames


def _copy_frame(cur, df: pd.DataFrame, target: str) -> None:
    """Envia um DataFrame para o PostgreSQL com COPY (rápido e sem inferir tipos).

    convert_dtypes() mantém inteiros como inteiros mesmo havendo nulos
    (sem isso o pandas escreveria 7.0 numa coluna INTEGER).
    """
    buf = io.StringIO()
    df.convert_dtypes().to_csv(buf, index=False, header=False, na_rep="")
    buf.seek(0)
    cols = ", ".join(df.columns)
    cur.copy_expert(f"COPY {target} ({cols}) FROM STDIN WITH (FORMAT csv, NULL '')", buf)


def load(dw_conn, frames: dict[str, pd.DataFrame], batch_id: str) -> dict[str, int]:
    """Substitui a staging pelo conteúdo extraído. Devolve linhas por tabela."""
    extracted_at = datetime.now(timezone.utc).isoformat()
    counts: dict[str, int] = {}
    try:
        with dw_conn.cursor() as cur:
            stg_tables = ", ".join(f"stg.stg_{t}" for t in TABLES)
            cur.execute(f"TRUNCATE {stg_tables}")
            for table, df in frames.items():
                out = df.copy()
                out["_batch_id"] = batch_id
                out["_extracted_at"] = extracted_at
                _copy_frame(cur, out, f"stg.stg_{table}")

                cur.execute(f"SELECT count(*) FROM stg.stg_{table}")
                loaded = cur.fetchone()[0]
                if loaded != len(df):
                    raise RuntimeError(
                        f"stg.stg_{table}: {loaded} linhas carregadas, {len(df)} extraídas"
                    )
                counts[table] = loaded
        dw_conn.commit()
    except Exception:
        dw_conn.rollback()
        raise
    return counts
