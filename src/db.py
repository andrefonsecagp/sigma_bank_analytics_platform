"""Funções de acesso às bases de dados (Elemento 2)."""
from __future__ import annotations

import re
import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url

from src.config import SQL_DIR

# Linhas "BEGIN;" e "COMMIT;" sozinhas num ficheiro SQL. O pipeline corre
# vários ficheiros dentro de UMA transação que ele próprio controla, por
# isso retira estas linhas antes de executar (o ficheiro não é alterado).
_TX_LINE = re.compile(r"^\s*(BEGIN|COMMIT)\s*;\s*$", re.IGNORECASE | re.MULTILINE)


def engine(url: str) -> Engine:
    """Engine SQLAlchemy (usado pelo pandas para ler)."""
    return create_engine(url, future=True)


def raw_connection(url: str):
    """Ligação psycopg2 direta (usada para COPY e para correr ficheiros SQL)."""
    u = make_url(url)
    return psycopg2.connect(
        host=u.host, port=u.port or 5432, dbname=u.database,
        user=u.username, password=u.password,
    )


def read_sql_file(relative_path: str, strip_transaction: bool = False) -> str:
    sql = (SQL_DIR / relative_path).read_text(encoding="utf-8")
    if strip_transaction:
        sql = _TX_LINE.sub("", sql)
    return sql


def sql_file_exists(relative_path: str) -> bool:
    return (SQL_DIR / relative_path).is_file()


def run_sql_file(cur, relative_path: str, strip_transaction: bool = False) -> None:
    """Executa um ficheiro SQL completo (vários comandos, blocos DO incluídos)."""
    cur.execute(read_sql_file(relative_path, strip_transaction))


def drain_notices(conn) -> list[str]:
    """Devolve e limpa os avisos (RAISE WARNING/NOTICE) recebidos do PostgreSQL."""
    notes = [n.strip() for n in conn.notices]
    conn.notices.clear()
    return notes

