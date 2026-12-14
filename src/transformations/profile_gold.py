"""Perfil dos dados do data warehouse (Elemento 2) — enunciado, secção 8.1.

Gera docs/data_profile/gold_profile.md com, para as 6 tabelas do star schema
(schema gold) e por coluna: tipo, nulos, valores distintos, unicidade,
mínimo e máximo, e a distribuição dos valores nas colunas com poucos valores
distintos. Acrescenta verificações próprias do modelo dimensional:
versões SCD Tipo 2 da dim_customer e integridade das chaves da tabela de factos.

As colunas boolean (current_flag, is_weekend) não aceitam min/max no
PostgreSQL: para elas mostra-se a contagem de TRUE e FALSE.

Corre depois do pipeline (lê o data warehouse no estado atual):
    python -m src.transformations.profile_gold
"""
from __future__ import annotations

import sys
from datetime import datetime

from src import config
from src.db import raw_connection

OUT = config.ROOT / "docs" / "data_profile" / "gold_profile.md"
LOW_CARDINALITY = 20  # mostra a distribuição se a coluna tiver até 20 valores distintos

# tabela -> (chave primária, descrição)
TABLES = {
    "dim_time": ("date_sk", "Dimensão tempo, gerada dia a dia"),
    "dim_agency": ("agency_sk", "Dimensão agência, SCD Tipo 1"),
    "dim_customer": ("customer_sk", "Dimensão cliente, SCD Tipo 2 (district, risk_segment)"),
    "dim_account": ("account_sk", "Dimensão conta, SCD Tipo 1"),
    "dim_transaction_type": ("transaction_type_sk", "Dimensão tipo de movimento"),
    "fact_bank_transaction": ("transaction_id", "Tabela de factos, grão: um movimento numa conta"),
}

# chave estrangeira da tabela de factos -> dimensão
FACT_FKS = {
    "date_sk": "dim_time",
    "customer_sk": "dim_customer",
    "agency_sk": "dim_agency",
    "account_sk": "dim_account",
    "transaction_type_sk": "dim_transaction_type",
}


def fmt(n) -> str:
    return f"{n:,}".replace(",", " ")


def columns(cur, table: str) -> list[tuple[str, str]]:
    cur.execute("""SELECT column_name, data_type FROM information_schema.columns
                   WHERE table_schema = 'gold' AND table_name = %s
                   ORDER BY ordinal_position""", (table,))
    return cur.fetchall()


def profile_table(cur, table: str, pk: str, desc: str) -> list[str]:
    full = f"gold.{table}"
    cur.execute(f"SELECT count(*) FROM {full}")
    total = cur.fetchone()[0]
    lines = [f"## {full}", "", f"{desc}. Linhas: **{fmt(total)}** · Chave primária: `{pk}`", "",
             "| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |",
             "|---|---|---:|---:|---:|:-:|---|---|"]
    distributions = []
    for col, dtype in columns(cur, table):
        if dtype == "boolean":
            # min/max não existem para boolean: conta TRUE e FALSE
            cur.execute(f"""SELECT count(*) FILTER (WHERE {col} IS NULL),
                                   count(DISTINCT {col}),
                                   count(*) FILTER (WHERE {col}),
                                   count(*) FILTER (WHERE NOT {col})
                            FROM {full}""")
            nulls, distinct, n_true, n_false = cur.fetchone()
            mn, mx = "—", "—"
            distributions.append(f"- `{col}`: TRUE ({n_true}), FALSE ({n_false})")
        else:
            cur.execute(f"""SELECT count(*) FILTER (WHERE {col} IS NULL),
                                   count(DISTINCT {col}),
                                   min({col})::text, max({col})::text
                            FROM {full}""")
            nulls, distinct, mn, mx = cur.fetchone()
            if 0 < distinct <= LOW_CARDINALITY and distinct < total - nulls:
                cur.execute(f"SELECT {col}::text, count(*) FROM {full} GROUP BY 1 ORDER BY 2 DESC, 1")
                vals = ", ".join(f"{v} ({n})" for v, n in cur.fetchall())
                distributions.append(f"- `{col}`: {vals}")
        pct = 100 * nulls / total if total else 0
        unique = "sim" if total and distinct == total - nulls else "não"
        lines.append(f"| `{col}` | {dtype} | {nulls} | {pct:.1f}% | {fmt(distinct)} | {unique} "
                     f"| {mn} | {mx} |")
    if distributions:
        lines += ["", "Distribuição dos valores:", ""] + distributions
    lines.append("")
    return lines


def model_checks(cur) -> list[str]:
    """Verificações próprias do star schema: SCD Tipo 2 e chaves da tabela de factos."""
    lines = ["## Verificações do modelo dimensional", ""]

    cur.execute("""SELECT count(*), count(DISTINCT customer_id),
                          count(*) FILTER (WHERE current_flag),
                          count(DISTINCT customer_id) FILTER (WHERE current_flag)
                   FROM gold.dim_customer""")
    versions, customers, current, customers_current = cur.fetchone()
    cur.execute("""SELECT n, count(*) FROM (
                       SELECT customer_id, count(*) AS n FROM gold.dim_customer GROUP BY 1) v
                   GROUP BY n ORDER BY n""")
    per_customer = ", ".join(f"{n} versão(ões): {fmt(c)} clientes" for n, c in cur.fetchall())
    cur.execute("""SELECT count(*) FROM gold.dim_customer a JOIN gold.dim_customer b
                     ON a.customer_id = b.customer_id AND a.customer_sk < b.customer_sk
                    AND a.valid_from <= b.valid_to AND b.valid_from <= a.valid_to""")
    overlaps = cur.fetchone()[0]
    cur.execute("""SELECT count(*) FROM gold.dim_customer
                   WHERE current_flag <> (valid_to = DATE '9999-12-31')""")
    flag_mismatch = cur.fetchone()[0]
    lines += ["### dim_customer (SCD Tipo 2)", "",
              "| Verificação | Resultado |", "|---|---|",
              f"| Versões / clientes | {fmt(versions)} versões para {fmt(customers)} clientes |",
              f"| Versões por cliente | {per_customer} |",
              f"| Versões correntes | {fmt(current)} (clientes com versão corrente: {fmt(customers_current)}) |",
              f"| Clientes sem versão corrente (apagados na origem) | {fmt(customers - customers_current)} |",
              f"| Períodos de validade sobrepostos | {overlaps} |",
              f"| current_flag incoerente com valid_to = 9999-12-31 | {flag_mismatch} |",
              ""]

    lines += ["### fact_bank_transaction (integridade e grão)", "",
              "| Verificação | Resultado |", "|---|---|"]
    cur.execute("SELECT count(*), count(DISTINCT transaction_id), sum(amount) FROM gold.fact_bank_transaction")
    rows, distinct_ids, amount = cur.fetchone()
    lines.append(f"| Linhas / transaction_id distintos (grão) | {fmt(rows)} / {fmt(distinct_ids)} |")
    lines.append(f"| Soma de amount | {amount:,.2f} €".replace(",", " ") + " |")
    for fk, dim in FACT_FKS.items():
        cur.execute(f"""SELECT count(*) FROM gold.fact_bank_transaction f
                        LEFT JOIN gold.{dim} d USING ({fk}) WHERE d.{fk} IS NULL""")
        lines.append(f"| Factos sem correspondência em {dim} (`{fk}`) | {cur.fetchone()[0]} |")
    cur.execute("""SELECT count(*) FROM gold.fact_bank_transaction f
                   JOIN gold.dim_time t USING (date_sk)
                   JOIN gold.dim_customer c USING (customer_sk)
                   WHERE t.full_date NOT BETWEEN c.valid_from AND c.valid_to""")
    lines.append(f"| Factos ligados a uma versão de cliente fora da validade | {cur.fetchone()[0]} |")
    lines.append("")
    return lines


def profile(conn) -> str:
    lines = [
        "# Perfil dos dados — data warehouse (schema gold)",
        "",
        f"Gerado por `src/transformations/profile_gold.py` em "
        f"{datetime.now():%Y-%m-%d %H:%M}, sobre o data warehouse no estado atual.",
        "",
    ]
    with conn.cursor() as cur:
        cur.execute("""SELECT as_of_date, finished_at FROM etl.run_log
                       WHERE status = 'success' ORDER BY finished_at DESC LIMIT 1""")
        last = cur.fetchone()
        if last:
            lines += [f"Última execução com sucesso do pipeline: data de referência `{last[0]}`.", ""]
        lines += ["As colunas boolean não têm mínimo nem máximo; a distribuição mostra TRUE e FALSE.", ""]
        for table, (pk, desc) in TABLES.items():
            lines += profile_table(cur, table, pk, desc)
        lines += model_checks(cur)
    conn.rollback()
    return "\n".join(lines)


def main() -> int:
    conn = raw_connection(config.DW_DB_URL)
    try:
        md = profile(conn)
    finally:
        conn.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(md, encoding="utf-8")
    print(f"Perfil escrito em {OUT.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
