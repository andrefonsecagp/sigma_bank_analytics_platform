"""Perfil dos dados da staging (Elemento 2) — enunciado, secção 8.1.

Gera docs/data_profile/staging_profile.md com, por tabela e por coluna:
tipo, nulos, valores distintos, unicidade, mínimo e máximo, e a
distribuição dos valores nas colunas com poucos valores distintos.

Corre depois do pipeline (lê a staging da última execução):
    python -m src.transformations.profile_staging
"""
from __future__ import annotations

import sys
from datetime import datetime

from src import config
from src.db import raw_connection

OUT = config.ROOT / "docs" / "data_profile" / "staging_profile.md"
LOW_CARDINALITY = 20  # mostra a distribuição se a coluna tiver até 20 valores distintos


def profile(conn) -> str:
    lines = [
        "# Perfil dos dados — staging",
        "",
        f"Gerado por `src/transformations/profile_staging.py` em "
        f"{datetime.now():%Y-%m-%d %H:%M}, sobre a staging da última execução do pipeline.",
        "",
    ]
    with conn.cursor() as cur:
        cur.execute("SELECT max(_batch_id) FROM stg.stg_transactions")
        lines += [f"Execução (`_batch_id`): `{cur.fetchone()[0]}`", ""]

        for table, spec in config.TABLES.items():
            stg = f"stg.stg_{table}"
            cur.execute(f"SELECT count(*) FROM {stg}")
            total = cur.fetchone()[0]
            lines += [f"## {stg}", "",
                      f"Linhas: **{total:,}** · Chave: `{spec['pk']}`".replace(",", " "), "",
                      "| Coluna | Tipo | Nulos | % nulos | Distintos | Única | Mínimo | Máximo |",
                      "|---|---|---:|---:|---:|:-:|---|---|"]
            distributions = []
            for col in spec["columns"]:
                cur.execute("""SELECT data_type FROM information_schema.columns
                               WHERE table_schema = 'stg' AND table_name = %s AND column_name = %s""",
                            (f"stg_{table}", col))
                dtype = cur.fetchone()[0]
                cur.execute(f"""SELECT count(*) FILTER (WHERE {col} IS NULL),
                                       count(DISTINCT {col}),
                                       min({col})::text, max({col})::text
                                FROM {stg}""")
                nulls, distinct, mn, mx = cur.fetchone()
                pct = 100 * nulls / total if total else 0
                unique = "sim" if total and distinct == total - nulls else "não"
                lines.append(f"| `{col}` | {dtype} | {nulls} | {pct:.1f}% | {distinct:,} | {unique} "
                             f"| {mn} | {mx} |".replace(",", " "))
                if 0 < distinct <= LOW_CARDINALITY and distinct < total - nulls:
                    cur.execute(f"SELECT {col}::text, count(*) FROM {stg} GROUP BY 1 ORDER BY 2 DESC")
                    vals = ", ".join(f"{v} ({n})" for v, n in cur.fetchall())
                    distributions.append(f"- `{col}`: {vals}")
            if distributions:
                lines += ["", "Distribuição dos valores:", ""] + distributions
            lines.append("")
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
