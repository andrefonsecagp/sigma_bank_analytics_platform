"""Teste de consistência dos KPIs (Elemento 4 — KPI + SQL).

Só lê o data warehouse. Corre depois do pipeline e de src.analytics.kpis:
    python -m tests.test_kpis

Verifica que:
  * as medidas aditivas batem certo entre views e com a tabela de factos
    (a soma das partes é igual ao total);
  * os rácios são recalculados das componentes aditivas, e não somados;
  * a leitura "como é agora" redistribui o volume sem o criar nem perder;
  * os clientes ativos NÃO são aditivos (somar por faixa conta clientes
    repetidos), o que justifica recalculá-los em cada nível.
"""
from __future__ import annotations

import sys
from decimal import Decimal

from src import config
from src.db import raw_connection

_falhas = 0


def one(cur, sql):
    cur.execute(sql)
    return cur.fetchone()[0]


def check(cond: bool, msg: str) -> None:
    global _falhas
    print(("  OK    " if cond else "  FALHA ") + msg)
    if not cond:
        _falhas += 1


def main() -> int:
    conn = raw_connection(config.DW_DB_URL)
    conn.autocommit = True
    cur = conn.cursor()

    print("== Views")
    views = ["v_movimento", "kpi_resumo", "kpi_p1_faixa_etaria", "kpi_p1_distrito",
             "kpi_p2_segmento", "kpi_p2_segmento_tipo", "kpi_p3_mensal", "kpi_p3_anual",
             "kpi_scd2_segmento", "kpi_scd2_clientes_alterados"]
    for v in views:
        n = one(cur, f"SELECT count(*) FROM analytics.{v}")
        check(n > 0, f"analytics.{v} tem {n} linhas")

    cur.execute("SELECT volume_total, volume_dep_transf, movimentos, clientes_ativos, "
                "volume_por_cliente, valor_medio_movimento FROM analytics.kpi_resumo")
    vol, vol_dt, mov, ativos, vol_cli, val_med = cur.fetchone()

    print("\n== Medidas aditivas: a soma das partes é o total")
    check(mov == one(cur, "SELECT count(*) FROM gold.fact_bank_transaction"),
          f"movimentos do resumo = linhas da tabela de factos ({mov})")
    check(vol == one(cur, "SELECT sum(amount) FROM gold.fact_bank_transaction"),
          "volume do resumo = soma de amount na tabela de factos")
    check(one(cur, "SELECT sum(movimentos) FROM analytics.kpi_p1_faixa_etaria") == mov,
          "P1: soma dos movimentos por faixa etária = total")
    check(one(cur, "SELECT sum(volume) FROM analytics.kpi_p1_faixa_etaria") == vol,
          "P1: soma do volume por faixa etária = total")
    check(one(cur, "SELECT sum(volume) FROM analytics.kpi_p1_distrito") == vol,
          "P1: soma do volume por distrito = total")
    check(one(cur, "SELECT sum(volume) FROM analytics.kpi_p2_segmento") == vol_dt,
          "P2: soma do volume por segmento = volume de depósitos e transferências")
    check(one(cur, "SELECT sum(volume) FROM analytics.kpi_p2_segmento_tipo") == vol,
          "P2: soma do volume por segmento e tipo = total")
    check(one(cur, "SELECT sum(volume) FROM analytics.kpi_p3_mensal") ==
          one(cur, "SELECT sum(volume) FROM analytics.kpi_p3_anual") == vol_dt,
          "P3: soma mensal = soma anual = volume de depósitos e transferências")

    print("\n== Medidas não aditivas: recalculadas, nunca somadas")
    check(vol_cli == round(vol / ativos, 2),
          f"volume por cliente = volume / clientes ativos ({vol_cli})")
    check(val_med == round(vol / mov, 2),
          f"valor médio = volume / movimentos ({val_med})")
    pesos = one(cur, "SELECT sum(peso_volume_pct) FROM analytics.kpi_p2_segmento")
    check(abs(pesos - Decimal(100)) <= Decimal("0.2"),
          f"P2: pesos dos segmentos somam 100% ({pesos}%, arredondamentos)")
    soma_ativos = one(cur, "SELECT sum(clientes_ativos) FROM analytics.kpi_p1_faixa_etaria")
    check(soma_ativos >= ativos,
          f"clientes ativos não são aditivos: soma por faixa {soma_ativos} ≥ total {ativos} "
          "(um cliente que muda de faixa conta em ambas)")

    print("\n== P3: meses completos e incompletos")

    cur.execute("""
        SELECT count(*)
        FROM analytics.kpi_p3_mensal
        WHERE mes_completo = FALSE
          AND variacao_mensal_pct IS NOT NULL
    """)
    incompletos_com_variacao = cur.fetchone()[0]

    check(
        incompletos_com_variacao == 0,
        "meses incompletos não apresentam variação mensal"
    )

    print("\n== SCD Tipo 2: como era vs como é agora")
    era = one(cur, "SELECT sum(volume_como_era) FROM analytics.kpi_scd2_segmento")
    agora = one(cur, "SELECT sum(volume_como_e_agora) FROM analytics.kpi_scd2_segmento")
    sem_versao = one(cur, """SELECT COALESCE(sum(valor), 0) FROM analytics.v_movimento
                             WHERE segmento_atual IS NULL
                               AND tipo_movimento IN ('Depósito', 'Transferência')""")
    check(era == vol_dt, "total 'como era' = volume de depósitos e transferências")
    check(agora == era - sem_versao,
          f"total 'como é agora' = 'como era' − clientes sem versão atual ({sem_versao})")
    check(one(cur, "SELECT sum(diferenca) FROM analytics.kpi_scd2_segmento") == -sem_versao,
          "as diferenças por segmento anulam-se (o volume só muda de segmento)")
    check(one(cur, """SELECT count(*) FROM analytics.v_movimento
                      WHERE segmento_como_era IS NULL OR faixa_etaria IS NULL""") == 0,
          "todos os movimentos têm segmento e faixa etária")

    conn.close()
    print("\nTodos os testes passaram." if _falhas == 0 else f"\n{_falhas} teste(s) falharam.")
    return 0 if _falhas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
