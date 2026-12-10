"""Validações técnicas da staging (Elemento 2).

As validações VERIFICAM e REGISTAM; não alteram dados. A staging é uma
cópia fiel da origem (enunciado, secção 4): um problema nos dados é
corrigido na origem (no gerador, Elemento 1), não escondido aqui.

Política de erros:
  critical -> o pipeline pára antes de tocar no data warehouse
              (carregar dados com chaves vazias ou repetidas quebraria o
              grão da tabela de factos ou o SCD Tipo 2).
  warning  -> regista e continua (o merge sabe lidar com o caso, por
              exemplo ignorando movimentos sem conta, mas fica evidência).

Cada verificação é uma query que conta as linhas com problema.
"""
from __future__ import annotations

from src.config import TABLES

# Domínios esperados (definidos com o gerador de dados do Elemento 1).
RISK_SEGMENTS = ("Baixo", "Médio", "Alto")
TRANSACTION_TYPES = ("Depósito", "Levantamento", "Transferência")
ACCOUNT_TYPES = ("Corrente", "Poupança")
DISTRICTS = (
    "Aveiro", "Beja", "Braga", "Bragança", "Castelo Branco", "Coimbra", "Évora",
    "Faro", "Guarda", "Leiria", "Lisboa", "Portalegre", "Porto", "Santarém",
    "Setúbal", "Viana do Castelo", "Vila Real", "Viseu",
    "Região Autónoma dos Açores", "Região Autónoma da Madeira",
)


def _in_list(values: tuple[str, ...]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def _checks() -> list[tuple[str, str, str, str]]:
    """(nome, tabela, severidade, query que devolve o nº de linhas com problema)."""
    checks: list[tuple[str, str, str, str]] = []

    for table, spec in TABLES.items():
        stg, pk = f"stg.stg_{table}", spec["pk"]
        # Tabela vazia: o merge apagaria/fecharia tudo no data warehouse.
        checks.append(("tabela não vazia", table, "critical",
                       f"SELECT CASE WHEN EXISTS (SELECT 1 FROM {stg}) THEN 0 ELSE 1 END"))
        checks.append((f"{pk} não nulo", table, "critical",
                       f"SELECT count(*) FROM {stg} WHERE {pk} IS NULL"))
        checks.append((f"{pk} único", table, "critical",
                       f"SELECT coalesce(sum(n - 1), 0) FROM "
                       f"(SELECT count(*) n FROM {stg} GROUP BY {pk} HAVING count(*) > 1) x"))
        other = [c for c in spec["columns"] if c != pk]
        null_cond = " OR ".join(f"{c} IS NULL" for c in other)
        checks.append(("colunas obrigatórias não nulas", table, "warning",
                       f"SELECT count(*) FROM {stg} WHERE {null_cond}"))

    # Integridade referencial (a staging não tem FKs: verifica-se aqui)
    checks += [
        ("movimento com conta existente", "transactions", "warning",
         "SELECT count(*) FROM stg.stg_transactions t WHERE NOT EXISTS "
         "(SELECT 1 FROM stg.stg_accounts a WHERE a.account_id = t.account_id)"),
        ("conta com cliente existente", "accounts", "warning",
         "SELECT count(*) FROM stg.stg_accounts a WHERE NOT EXISTS "
         "(SELECT 1 FROM stg.stg_customers c WHERE c.customer_id = a.customer_id)"),
        ("conta com agência existente", "accounts", "warning",
         "SELECT count(*) FROM stg.stg_accounts a WHERE NOT EXISTS "
         "(SELECT 1 FROM stg.stg_agencies g WHERE g.agency_id = a.agency_id)"),
    ]

    # Domínios
    checks += [
        ("risk_segment no domínio", "customers", "warning",
         f"SELECT count(*) FROM stg.stg_customers WHERE risk_segment NOT IN ({_in_list(RISK_SEGMENTS)})"),
        ("district é um distrito português", "customers", "warning",
         f"SELECT count(*) FROM stg.stg_customers WHERE district NOT IN ({_in_list(DISTRICTS)})"),
        ("district é um distrito português", "agencies", "warning",
         f"SELECT count(*) FROM stg.stg_agencies WHERE district NOT IN ({_in_list(DISTRICTS)})"),
        ("account_type no domínio", "accounts", "warning",
         f"SELECT count(*) FROM stg.stg_accounts WHERE account_type NOT IN ({_in_list(ACCOUNT_TYPES)})"),
        ("transaction_type no domínio", "transactions", "warning",
         f"SELECT count(*) FROM stg.stg_transactions WHERE transaction_type NOT IN ({_in_list(TRANSACTION_TYPES)})"),
        ("amount positivo", "transactions", "warning",
         "SELECT count(*) FROM stg.stg_transactions WHERE amount <= 0"),
    ]

    # Integridade temporal
    checks += [
        ("movimento não anterior à abertura da conta", "transactions", "warning",
         "SELECT count(*) FROM stg.stg_transactions t JOIN stg.stg_accounts a USING (account_id) "
         "WHERE t.transaction_date < a.opening_date"),
        ("conta não anterior ao registo do cliente", "accounts", "warning",
         "SELECT count(*) FROM stg.stg_accounts a JOIN stg.stg_customers c USING (customer_id) "
         "WHERE a.opening_date < c.registration_date"),
        ("movimento não posterior à data de referência", "transactions", "warning",
         "SELECT count(*) FROM stg.stg_transactions "
         "WHERE transaction_date > current_setting('sigma.as_of')::date"),
        ("cliente maior de idade no registo", "customers", "warning",
         "SELECT count(*) FROM stg.stg_customers "
         "WHERE registration_date < birth_date + INTERVAL '18 years'"),
    ]
    return checks


def validate(dw_conn, as_of: str) -> list[dict]:
    """Corre todas as verificações. Devolve uma lista de resultados."""
    results = []
    with dw_conn.cursor() as cur:
        cur.execute("SELECT set_config('sigma.as_of', %s, false)", (as_of,))
        for name, table, severity, query in _checks():
            cur.execute(query)
            failed = int(cur.fetchone()[0])
            results.append({
                "check": name,
                "table": table,
                "severity": severity,
                "failed_rows": failed,
                "status": "ok" if failed == 0 else "fail",
            })
    dw_conn.rollback()  # só leituras
    return results


def has_critical_failure(results: list[dict]) -> bool:
    return any(r["severity"] == "critical" and r["status"] == "fail" for r in results)
