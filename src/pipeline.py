"""Pipeline ETL do Sigma Bank (Elemento 2): origem -> staging -> data warehouse.

Uso (a partir da raiz do repositório):
    python -m src.pipeline                      # data de referência = hoje
    python -m src.pipeline --as-of 2026-12-10   # data de referência explícita

Passos:
  1. Estruturas: cria schemas e tabelas que ainda não existam (stg, gold,
     etl). Nunca apaga nada: o data warehouse é persistente.
  2. Extração completa da origem (utilizador só de leitura) e substituição
     da staging, numa transação.
  3. Validações técnicas da staging. Falha crítica -> pára aqui, sem tocar
     no data warehouse.
  4. Merge no data warehouse, numa ÚNICA transação: dimensões (Time,
     Agency, Customer SCD2, Account, Transaction_Type) e depois factos.
     Se algum passo falhar, nada é escrito no data warehouse.
  5. Registo da execução em etl.run_log, com as linhas inseridas,
     atualizadas e apagadas em cada tabela do schema gold (lidas de
     pg_stat_xact_user_tables, ou seja, contadas pelo próprio PostgreSQL
     dentro da transação). Uma 2.ª execução sem alterações na origem
     mostra 0 em tudo.

A data de referência (--as-of) é a data em que o pipeline "vê" a origem.
Serve de valid_from às novas versões SCD Tipo 2 e permite reproduzir o
cenário de demonstração com datas fixas.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone

from src import config
from src.db import drain_notices, engine, raw_connection, run_sql_file, sql_file_exists
from src.ingestion.extract_load_staging import extract, load
from src.transformations.validate_staging import has_critical_failure, validate


def log(msg: str = "") -> None:
    print(msg, flush=True)


def ensure_structures(dw_conn) -> list[str]:
    """Corre os DDL idempotentes. Devolve os ficheiros em falta."""
    missing = []
    with dw_conn.cursor() as cur:
        for f in config.DDL_FILES:
            if sql_file_exists(f):
                run_sql_file(cur, f)
            else:
                missing.append(f)
    dw_conn.commit()
    drain_notices(dw_conn)  # descarta os NOTICE "already exists" dos DDL
    return missing


def merge_dw(dw_conn, as_of: str) -> tuple[dict, list[str], list[str]]:
    """Corre todos os merges numa transação. Devolve (alterações, avisos, ficheiros em falta)."""
    missing, notices = [], []
    try:
        with dw_conn.cursor() as cur:
            cur.execute("SELECT set_config('sigma.as_of', %s, true)", (as_of,))  # SET LOCAL
            for f in config.DW_LOAD_FILES:
                if not sql_file_exists(f):
                    missing.append(f)
                    continue
                log(f"   - {f}")
                run_sql_file(cur, f, strip_transaction=True)
                notices += drain_notices(dw_conn)

            # Contagens da própria transação, tabela a tabela
            cur.execute("""
                SELECT relname, n_tup_ins, n_tup_upd, n_tup_del
                FROM pg_stat_xact_user_tables
                WHERE schemaname = 'gold'
                ORDER BY relname
            """)
            changes = {r[0]: {"inserted": r[1], "updated": r[2], "deleted": r[3]}
                       for r in cur.fetchall()}
        dw_conn.commit()
    except Exception:
        dw_conn.rollback()
        raise
    return changes, notices, missing


def write_run_log(dw_conn, run_id, as_of, started_at, status, staging_rows=None,
                  validation=None, dw_changes=None, error=None) -> None:
    with dw_conn.cursor() as cur:
        cur.execute("""
            INSERT INTO etl.run_log (run_id, as_of_date, started_at, finished_at, status,
                                     staging_rows, validation, dw_changes, error_message)
            VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)
            ON CONFLICT (run_id) DO UPDATE
            SET finished_at = now(), status = EXCLUDED.status,
                staging_rows = EXCLUDED.staging_rows, validation = EXCLUDED.validation,
                dw_changes = EXCLUDED.dw_changes, error_message = EXCLUDED.error_message
        """, (run_id, as_of, started_at, status,
              json.dumps(staging_rows) if staging_rows is not None else None,
              json.dumps(validation, ensure_ascii=False) if validation is not None else None,
              json.dumps(dw_changes) if dw_changes is not None else None,
              error))
    dw_conn.commit()


def print_changes(changes: dict) -> None:
    log(f"   {'tabela':<26}{'inseridas':>11}{'atualizadas':>13}{'apagadas':>10}")
    for t, c in changes.items():
        log(f"   {t:<26}{c['inserted']:>11}{c['updated']:>13}{c['deleted']:>10}")
    total = sum(c["inserted"] + c["updated"] + c["deleted"] for c in changes.values())
    log(f"   total de escritas no data warehouse: {total}")


def run(as_of: str) -> int:
    started_at = datetime.now(timezone.utc)
    run_id = started_at.strftime("%Y%m%dT%H%M%S%fZ")
    log(f"== Pipeline Sigma Bank | execução {run_id} | data de referência {as_of}")

    dw_conn = raw_connection(config.DW_DB_URL)
    staging_rows = validation = None
    try:
        log("1. Estruturas (stg, gold, etl)")
        missing_ddl = ensure_structures(dw_conn)
        for f in missing_ddl:
            log(f"   AVISO: {f} não existe neste branch (ignorado)")
        write_run_log(dw_conn, run_id, as_of, started_at, "running")

        log("2. Extração da origem -> staging")
        frames = extract(engine(config.SOURCE_DB_URL))
        staging_rows = load(dw_conn, frames, batch_id=run_id)
        for t, n in staging_rows.items():
            log(f"   stg.stg_{t:<14} {n:>8} linhas")

        log("3. Validações da staging")
        validation = validate(dw_conn, as_of)
        for r in validation:
            if r["status"] != "ok":
                tag = "ERRO " if r["severity"] == "critical" else "AVISO"
                log(f"   {tag} {r['table']}: {r['check']} -> {r['failed_rows']} linhas")
        ok = sum(r["status"] == "ok" for r in validation)
        log(f"   {ok}/{len(validation)} verificações sem problemas")
        if has_critical_failure(validation):
            raise RuntimeError("Falha crítica nas validações: data warehouse não foi alterado")

        log("4. Merge no data warehouse (uma transação)")
        changes, notices, missing_load = merge_dw(dw_conn, as_of)
        for f in missing_load:
            log(f"   AVISO: {f} não existe neste branch (ignorado)")
        for n in notices:
            if not n.startswith("NOTICE"):
                log(f"   {n}")

        log("5. Resultado")
        print_changes(changes)
        write_run_log(dw_conn, run_id, as_of, started_at, "success",
                      staging_rows, validation, changes)
        log("== Concluído com sucesso")
        return 0
    except Exception as exc:  # regista a falha e devolve código de erro
        dw_conn.rollback()
        try:
            write_run_log(dw_conn, run_id, as_of, started_at, "failed",
                          staging_rows, validation, None, str(exc))
        except Exception:
            pass
        log(f"== FALHOU: {str(exc).splitlines()[0]}")
        return 1
    finally:
        dw_conn.close()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Pipeline ETL Sigma Bank")
    p.add_argument("--as-of", default=date.today().isoformat(),
                   help="data de referência da execução (AAAA-MM-DD); por omissão, hoje")
    args = p.parse_args(argv)
    date.fromisoformat(args.as_of)  # valida o formato
    return run(args.as_of)


if __name__ == "__main__":
    sys.exit(main())
