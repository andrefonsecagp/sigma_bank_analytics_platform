"""Teste ponta a ponta do pipeline com um cenário CDC (Elemento 2).

APAGA E RECRIA a origem e o data warehouse. Por isso só corre com --reset:

    python -m tests.test_cdc_scenario --reset

Cenário (datas fixas, resultado reprodutível):
  Dia 1 (2026-12-08)  carga inicial da origem a partir dos CSV
                      -> execução 1: carrega tudo
                      -> execução 2: não escreve nada (idempotência)
  Dia 2 (2026-12-10)  alterações feitas pela "aplicação" do banco na origem:
     A. 3 clientes passam de risco Baixo para Alto (um muda também de
        distrito)                                         -> SCD Tipo 2
     B. 1 movimento novo de cada um desses clientes no dia 2026-12-10
        (deve ficar ligado à NOVA versão do cliente)      -> facto inserido
     C. 1 cliente novo, com 1 conta e 2 movimentos        -> inserções
     D. correção do nome de 1 cliente                     -> SCD Tipo 1
     E. correção do valor de 1 movimento                  -> facto atualizado
     F. anulação (remoção) de 2 movimentos                -> factos removidos
     G. encerramento de 1 cliente (cliente, contas e movimentos removidos)
                      -> execução 3: aplica tudo
                      -> execução 4: não escreve nada
"""
from __future__ import annotations

import argparse
import sys

from src import config
from src.db import raw_connection, sql_file_exists, read_sql_file
from src.ingestion import source_db
from src.pipeline import run

DAY1, DAY2 = "2026-12-08", "2026-12-10"


def q(conn, sql, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def one(conn, sql, params=None):
    return q(conn, sql, params)[0][0]


def last_run_writes(dw) -> int:
    changes = one(dw, "SELECT dw_changes FROM etl.run_log WHERE status = 'success' "
                      "ORDER BY started_at DESC LIMIT 1")
    return sum(v["inserted"] + v["updated"] + v["deleted"] for v in changes.values())


def check(cond: bool, msg: str) -> None:
    print(("  OK    " if cond else "  FALHA ") + msg)
    if not cond:
        raise AssertionError(msg)


def apply_day2_changes(src) -> dict:
    """Aplica o cenário do dia 2 na origem. Devolve os ids escolhidos."""
    with src.cursor() as cur:
        # A. três clientes de risco Baixo com movimentos (os de menor id)
        cur.execute("""
            SELECT c.customer_id, min(a.account_id)
            FROM customers c JOIN accounts a USING (customer_id)
            WHERE c.risk_segment = 'Baixo'
              AND EXISTS (SELECT 1 FROM transactions t WHERE t.account_id = a.account_id)
            GROUP BY c.customer_id ORDER BY c.customer_id LIMIT 3""")
        changed = cur.fetchall()
        changed_ids = [r[0] for r in changed]
        cur.execute("UPDATE customers SET risk_segment = 'Alto' WHERE customer_id = ANY(%s)",
                    (changed_ids,))
        cur.execute("UPDATE customers SET district = 'Porto' WHERE customer_id = %s",
                    (changed_ids[0],))
        # B. um movimento novo de cada um, no dia 2
        for i, (_, acc) in enumerate(changed, start=1):
            cur.execute("INSERT INTO transactions VALUES (%s, %s, 'Depósito', 1000.00, %s)",
                        (f"T90000{i}", acc, DAY2))
        # C. cliente novo
        cur.execute("""INSERT INTO customers VALUES
                       ('C900001', 'Cliente CDC Novo', '1990-05-01', 'Braga', 'Médio', '2026-12-10')""")
        cur.execute("INSERT INTO accounts VALUES ('A900001', 'C900001', 1, 'Corrente', '2026-12-10')")
        cur.execute(f"""INSERT INTO transactions VALUES
                        ('T900011', 'A900001', 'Depósito', 5000.00, '{DAY2}'),
                        ('T900012', 'A900001', 'Transferência', 250.00, '{DAY2}')""")
        # D. correção de nome (SCD Tipo 1), num cliente não alterado em A
        renamed = one(src, "SELECT min(customer_id) FROM customers "
                           "WHERE customer_id <> ALL(%s) AND customer_id <> 'C900001'", (changed_ids,))
        cur.execute("UPDATE customers SET name = name || ' (corrigido)' WHERE customer_id = %s",
                    (renamed,))
        # E. correção do valor de um movimento
        fixed_tx = one(src, "SELECT min(transaction_id) FROM transactions")
        cur.execute("UPDATE transactions SET amount = amount + 0.01 WHERE transaction_id = %s",
                    (fixed_tx,))
        # F. anulação de dois movimentos
        removed_tx = [r[0] for r in q(src, "SELECT transaction_id FROM transactions "
                                           "WHERE transaction_id < 'T9' "
                                           "ORDER BY transaction_id DESC LIMIT 2")]
        cur.execute("DELETE FROM transactions WHERE transaction_id = ANY(%s)", (removed_tx,))
        # G. encerramento de um cliente com movimentos (o de maior id), com contas e movimentos
        closed = one(src, "SELECT max(a.customer_id) FROM accounts a JOIN transactions t USING (account_id) "
                          "WHERE a.customer_id < 'C9' AND a.customer_id <> ALL(%s)", (changed_ids,))
        closed_tx = one(src, "SELECT count(*) FROM transactions t JOIN accounts a USING (account_id) "
                             "WHERE a.customer_id = %s", (closed,))
        cur.execute("DELETE FROM transactions WHERE account_id IN "
                    "(SELECT account_id FROM accounts WHERE customer_id = %s)", (closed,))
        cur.execute("DELETE FROM accounts WHERE customer_id = %s", (closed,))
        cur.execute("DELETE FROM customers WHERE customer_id = %s", (closed,))
    src.commit()
    return {"changed": changed_ids, "renamed": renamed, "fixed_tx": fixed_tx,
            "removed_tx": removed_tx, "closed": closed, "closed_tx": closed_tx}


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--reset", action="store_true",
                   help="confirma que a origem e o data warehouse podem ser apagados")
    if not p.parse_args(argv).reset:
        print("Este teste apaga a origem e o data warehouse. Corra com --reset para confirmar.")
        return 2

    print("== Preparação: origem no estado inicial, data warehouse vazio")
    source_db.init(config.SOURCE_CSV_DIR)
    dw = raw_connection(config.DW_DB_URL)
    # autocommit: as leituras do teste não podem deixar transações abertas,
    # senão o TRUNCATE da staging feito pelo pipeline fica à espera delas
    dw.autocommit = True
    with dw.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS gold, stg, etl CASCADE")

    print(f"\n== Execução 1 ({DAY1}): carga inicial")
    assert run(DAY1) == 0
    n_tx = one(dw, "SELECT count(*) FROM stg.stg_transactions")
    check(one(dw, "SELECT count(*) FROM gold.fact_bank_transaction") == n_tx,
          f"todos os {n_tx} movimentos carregados na tabela de factos")

    print(f"\n== Execução 2 ({DAY1}): sem alterações na origem")
    assert run(DAY1) == 0
    check(last_run_writes(dw) == 0, "segunda execução não escreveu nada no data warehouse")

    print(f"\n== Alterações na origem (dia {DAY2})")
    src = raw_connection(config.SOURCE_ADMIN_URL)
    ids = apply_day2_changes(src)
    src.close()
    for k, v in ids.items():
        print(f"  {k}: {v}")

    print(f"\n== Execução 3 ({DAY2}): integra as alterações")
    assert run(DAY2) == 0

    print("\n== Verificações")
    for cid in ids["changed"]:
        rows = q(dw, "SELECT risk_segment, valid_from::text, valid_to::text, current_flag "
                     "FROM gold.dim_customer WHERE customer_id = %s ORDER BY valid_from", (cid,))
        check(rows == [(rows[0][0], "1900-01-01", "2026-12-09", False),
                       ("Alto", DAY2, "9999-12-31", True)],
              f"{cid}: versão antiga fechada em 2026-12-09 e nova versão 'Alto' desde {DAY2}")
    check(one(dw, "SELECT district FROM gold.dim_customer WHERE customer_id = %s AND current_flag",
              (ids["changed"][0],)) == "Porto", f"{ids['changed'][0]}: distrito atual = Porto")

    old_ok = one(dw, """SELECT bool_and(NOT c.current_flag) FROM gold.fact_bank_transaction f
                        JOIN gold.dim_customer c USING (customer_sk)
                        WHERE c.customer_id = ANY(%s) AND f.transaction_id NOT LIKE 'T9%%'""",
                 (ids["changed"],))
    new_ok = one(dw, """SELECT bool_and(c.current_flag AND c.risk_segment = 'Alto')
                        FROM gold.fact_bank_transaction f JOIN gold.dim_customer c USING (customer_sk)
                        WHERE f.transaction_id IN ('T900001','T900002','T900003')""")
    check(old_ok, "movimentos antigos continuam ligados à versão antiga ('como era')")
    check(new_ok, "movimentos novos ligados à nova versão do cliente")

    check(one(dw, "SELECT count(*) FROM gold.dim_customer WHERE customer_id = 'C900001' "
                  "AND current_flag AND valid_from = '1900-01-01'") == 1, "cliente novo inserido")
    check(one(dw, "SELECT bool_and(name LIKE '%%(corrigido)') FROM gold.dim_customer "
                  "WHERE customer_id = %s", (ids["renamed"],)), "SCD Tipo 1: nome substituído")
    check(one(dw, "SELECT count(*) FROM gold.dim_customer WHERE customer_id = %s", (ids["renamed"],)) == 1,
          "SCD Tipo 1: não criou nova versão")
    closed = q(dw, "SELECT current_flag, valid_to::text FROM gold.dim_customer WHERE customer_id = %s",
               (ids["closed"],))
    check(closed == [(False, "2026-12-09")],
          "cliente encerrado: membro mantido na dimensão, sem versão corrente")
    check(one(dw, "SELECT count(*) FROM gold.fact_bank_transaction WHERE transaction_id = ANY(%s)",
              (ids["removed_tx"],)) == 0, "movimentos anulados removidos dos factos")
    src_amount = one(dw, "SELECT amount FROM stg.stg_transactions WHERE transaction_id = %s", (ids["fixed_tx"],))
    check(one(dw, "SELECT amount FROM gold.fact_bank_transaction WHERE transaction_id = %s",
              (ids["fixed_tx"],)) == src_amount, "valor corrigido atualizado no facto")
    expected = n_tx + 3 + 2 - 2 - ids["closed_tx"]
    check(one(dw, "SELECT count(*) FROM gold.fact_bank_transaction") == expected,
          f"nº de factos = {n_tx} + 5 novos - 2 anulados - {ids['closed_tx']} do cliente encerrado = {expected}")
    check(one(dw, """SELECT count(*) FROM gold.fact_bank_transaction f
                     JOIN gold.dim_customer c USING (customer_sk)
                     JOIN gold.dim_time d USING (date_sk)
                     WHERE d.full_date NOT BETWEEN c.valid_from AND c.valid_to""") == 0,
          "cada facto aponta para a versão de cliente válida na data do movimento")
    check(one(dw, "SELECT count(*) FROM (SELECT customer_id FROM gold.dim_customer WHERE current_flag "
                  "GROUP BY customer_id HAVING count(*) > 1) x") == 0,
          "no máximo uma versão corrente por cliente")

    print(f"\n== Execução 4 ({DAY2}): sem alterações na origem")
    assert run(DAY2) == 0
    check(last_run_writes(dw) == 0, "execução repetida não escreveu nada no data warehouse")

    if sql_file_exists("analytics/04_scd2_como_era_como_e_agora.sql"):
        print("\n== 'Como era' vs 'como é agora' (volume de depósitos e transferências por segmento)")
        sql = read_sql_file("analytics/04_scd2_como_era_como_e_agora.sql")
        no_comments = "\n".join(l for l in sql.splitlines() if not l.lstrip().startswith("--"))
        first_query = no_comments.split(";")[0]
        for r in q(dw, first_query):
            print(f"  {r[0]:<8} como era {r[1]:>15,.2f}  como é agora {r[2]:>15,.2f}  diferença {r[3]:>12,.2f}")

    dw.close()
    print("\nTodos os testes passaram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
