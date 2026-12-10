"""Sistema de origem simulado: Core Banking System (Elemento 2).

Faz o papel da "aplicação" do banco, que é quem escreve na base de dados
operacional. O pipeline NUNCA usa este módulo: só lê a origem.

Comandos (a partir da raiz do repositório):
    python -m src.ingestion.source_db init
        Cria as tabelas da origem e carrega o estado inicial a partir dos
        CSV do Elemento 1 (data/source). Substitui o que lá estiver: serve
        para pôr a origem no ponto de partida da demonstração.

    python -m src.ingestion.source_db apply-snapshot --snapshot 2
        Aplica um cenário CDC: para cada ficheiro <tabela>_snapshot_2.csv
        em data/snapshots, compara-o com a tabela da origem pela chave
        primária e aplica as diferenças como uma aplicação faria:
        DELETE das linhas que desapareceram, UPDATE das que mudaram e
        INSERT das novas. Tudo numa transação: se uma remoção violar uma
        chave estrangeira (por ex. apagar um cliente que ainda tem contas),
        nada é alterado e é mostrado o motivo.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg2

from src import config
from src.db import raw_connection, run_sql_file


def _csv_header(path: Path) -> list[str]:
    with path.open(encoding="utf-8") as fh:
        return [c.strip() for c in fh.readline().strip().split(",")]


def _copy_csv(cur, path: Path, target: str, expected_cols: list[str]) -> None:
    header = _csv_header(path)
    if set(header) != set(expected_cols):
        raise ValueError(f"{path.name}: colunas {header} diferentes das esperadas {expected_cols}")
    with path.open(encoding="utf-8") as fh:
        cur.copy_expert(
            f"COPY {target} ({', '.join(header)}) FROM STDIN WITH (FORMAT csv, HEADER true)", fh
        )


def init(csv_dir: Path) -> None:
    conn = raw_connection(config.SOURCE_ADMIN_URL)
    try:
        with conn.cursor() as cur:
            run_sql_file(cur, "source/00_create_source.sql")
            cur.execute("TRUNCATE " + ", ".join(config.TABLES))
            for table, spec in config.TABLES.items():  # pais antes dos filhos
                _copy_csv(cur, csv_dir / f"{table}.csv", table, spec["columns"])
                cur.execute(f"SELECT count(*) FROM {table}")
                print(f"  origem.{table:<14} {cur.fetchone()[0]:>8} linhas")
        conn.commit()
        print("Origem carregada com o estado inicial.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def apply_snapshot(snapshot: str, snap_dir: Path) -> int:
    files = {t: snap_dir / f"{t}_snapshot_{snapshot}.csv" for t in config.TABLES}
    files = {t: p for t, p in files.items() if p.is_file()}
    if not files:
        print(f"Nenhum ficheiro *_snapshot_{snapshot}.csv em {snap_dir}")
        return 1

    conn = raw_connection(config.SOURCE_ADMIN_URL)
    summary = {t: {"inserted": 0, "updated": 0, "deleted": 0} for t in files}
    try:
        with conn.cursor() as cur:
            # 1. Carregar cada snapshot para uma tabela temporária
            for table, path in files.items():
                cur.execute(f"CREATE TEMP TABLE snap_{table} (LIKE {table}) ON COMMIT DROP")
                _copy_csv(cur, path, f"snap_{table}", config.TABLES[table]["columns"])

            # 2. Remoções: filhos antes dos pais (ordem inversa das FKs)
            for table in reversed(list(files)):
                pk = config.TABLES[table]["pk"]
                cur.execute(f"DELETE FROM {table} t WHERE NOT EXISTS "
                            f"(SELECT 1 FROM snap_{table} s WHERE s.{pk} = t.{pk})")
                summary[table]["deleted"] = cur.rowcount

            # 3. Alterações e inserções: pais antes dos filhos
            for table in files:
                pk = config.TABLES[table]["pk"]
                cols = [c for c in config.TABLES[table]["columns"] if c != pk]
                tuple_t = ", ".join(f"t.{c}" for c in cols)
                tuple_s = ", ".join(f"s.{c}" for c in cols)
                cur.execute(
                    f"UPDATE {table} t SET " + ", ".join(f"{c} = s.{c}" for c in cols) +
                    f" FROM snap_{table} s WHERE s.{pk} = t.{pk} "
                    f"AND ({tuple_t}) IS DISTINCT FROM ({tuple_s})")
                summary[table]["updated"] = cur.rowcount
                all_cols = ", ".join(config.TABLES[table]["columns"])
                cur.execute(
                    f"INSERT INTO {table} ({all_cols}) SELECT {all_cols} FROM snap_{table} s "
                    f"WHERE NOT EXISTS (SELECT 1 FROM {table} t WHERE t.{pk} = s.{pk})")
                summary[table]["inserted"] = cur.rowcount
        conn.commit()
    except psycopg2.errors.ForeignKeyViolation as exc:
        conn.rollback()
        print("ERRO: o snapshot viola a integridade referencial da origem; nada foi alterado.")
        print(f"  {exc.diag.message_primary}")
        if exc.diag.message_detail:
            print(f"  {exc.diag.message_detail}")
        return 1
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(f"Snapshot {snapshot} aplicado à origem:")
    for t, c in summary.items():
        print(f"  {t:<14} inseridas {c['inserted']:>6} | alteradas {c['updated']:>6} "
              f"| apagadas {c['deleted']:>6}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Origem simulada (Core Banking System)")
    sub = p.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("init", help="criar e carregar a origem com o estado inicial")
    pi.add_argument("--csv-dir", type=Path, default=config.SOURCE_CSV_DIR)
    ps = sub.add_parser("apply-snapshot", help="aplicar um cenário CDC à origem")
    ps.add_argument("--snapshot", required=True, help="número do snapshot (ex.: 2)")
    ps.add_argument("--dir", type=Path, default=config.SNAPSHOT_DIR)
    args = p.parse_args(argv)

    if args.cmd == "init":
        init(args.csv_dir)
        return 0
    return apply_snapshot(args.snapshot, args.dir)


if __name__ == "__main__":
    sys.exit(main())
