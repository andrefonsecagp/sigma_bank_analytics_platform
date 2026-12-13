"""KPIs, resultados e gráficos do Sigma Bank (Elemento 4 — KPI + SQL).

Uso (a partir da raiz do repositório, depois de correr o pipeline):
    python -m src.analytics.kpis

1. Cria ou atualiza as views de KPIs (sql/analytics/10_kpi_views.sql).
2. Lê os KPIs do data warehouse.
3. Escreve docs/analytics/resultados_kpis.md, com as tabelas de resultados.
4. Desenha os gráficos em docs/figures/ (PNG, Matplotlib).

Só lê o data warehouse: não altera dimensões nem factos.
"""
from __future__ import annotations

import sys
from datetime import datetime

import matplotlib

matplotlib.use("Agg")  # sem ecrã: grava diretamente em ficheiro
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.db import engine, raw_connection, run_sql_file  # noqa: E402

VIEWS_FILE = "analytics/10_kpi_views.sql"
FIG_DIR = config.ROOT / "docs" / "figures"
RESULTS_MD = config.ROOT / "docs" / "analytics" / "resultados_kpis.md"

# Cores (paleta categórica fixa: a cor segue o tipo de movimento, nunca a ordem)
COR = {"Depósito": "#257de0", "Transferência": "#f47230", "Levantamento": "#00b894"}
AZUL, VERMELHO = "#257de0", "#ec4647"
TINTA, TINTA_2, GRELHA, EIXO = "#1a1a1a", "#666666", "#e7e7e7", "#c2c2c2"
ORDEM_SEGMENTO = ["Baixo", "Médio", "Alto"]


# ---------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------
def create_views() -> None:
    conn = raw_connection(config.DW_DB_URL)
    try:
        with conn.cursor() as cur:
            run_sql_file(cur, VIEWS_FILE)
        conn.commit()
    finally:
        conn.close()


def load_kpis() -> dict[str, pd.DataFrame]:
    queries = {
        "resumo": "SELECT * FROM analytics.kpi_resumo",
        "p1_idade": "SELECT * FROM analytics.kpi_p1_faixa_etaria ORDER BY faixa_etaria",
        "p1_distrito": "SELECT * FROM analytics.kpi_p1_distrito ORDER BY movimentos_por_cliente DESC",
        "p2": "SELECT * FROM analytics.kpi_p2_segmento",
        "p2_tipo": "SELECT * FROM analytics.kpi_p2_segmento_tipo",
        "p3_mensal": "SELECT * FROM analytics.kpi_p3_mensal ORDER BY ano, mes, tipo_movimento",
        "p3_anual": "SELECT * FROM analytics.kpi_p3_anual ORDER BY ano",
        "scd2": "SELECT * FROM analytics.kpi_scd2_segmento",
    }
    with engine(config.DW_DB_URL).connect() as conn:
        out = {k: pd.read_sql(q, conn) for k, q in queries.items()}
    for k in ("p2", "scd2"):  # ordem fixa dos segmentos
        out[k]["segmento"] = (
            out[k]["segmento"]
            .astype(str)
            .str.replace(r"[\[\]']", "", regex=True)
            .str.strip()
        )
        out[k] = (
            out[k]
            .set_index("segmento")
            .reindex(ORDEM_SEGMENTO)
            .dropna(how="all")
            .reset_index()
        )
    return out


# ---------------------------------------------------------------------
# Formatação
# ---------------------------------------------------------------------
def eur(v, casas=0) -> str:
    s = f"{float(v):,.{casas}f}".replace(",", " ").replace(".", ",")
    return f"{s} €"


def num(v, casas=0) -> str:
    return f"{float(v):,.{casas}f}".replace(",", " ").replace(".", ",")


def meur(v) -> str:
    return f"{float(v) / 1e6:,.1f} M€".replace(".", ",")


# ---------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------
def _estilo() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.weight": "normal",
        "font.size": 10,
        "axes.edgecolor": EIXO, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2, "ytick.color": TINTA_2,
        "axes.titlesize": 11, "axes.titleweight": "normal", "axes.titlecolor": TINTA,
        "axes.titlelocation": "left",
        "figure.dpi": 150, "savefig.bbox": "tight", "savefig.facecolor": "white",
    })


def _grelha_y(ax) -> None:
    ax.yaxis.grid(True, color=GRELHA, linewidth=0.8)
    ax.set_axisbelow(True)


def _titulo(fig, titulo: str, nota: str | None = None, y: float = 1.0) -> None:
    fig.suptitle(titulo, x=0.01, y=y, ha="left", va="bottom", fontsize=13,
                 fontweight="normal", color=TINTA)
    if nota:
        fig.text(0.01, -0.02, nota, ha="left", va="top", fontsize=8.5, color=TINTA_2)


def chart_p1(df: pd.DataFrame) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    rot = [f.split(". ", 1)[1] for f in df["faixa_etaria"]]
    for ax, col, titulo, fmt in [
        (axes[0], "movimentos_por_cliente", "Movimentos por cliente ativo", lambda v: num(v, 1)),
        (axes[1], "volume_por_cliente", "Volume por cliente ativo", eur),
    ]:
        bars = ax.bar(rot, df[col].astype(float), color=AZUL, width=0.55)
        ax.set_title(titulo)
        _grelha_y(ax)
        for b, v in zip(bars, df[col]):
            ax.annotate(fmt(v), (b.get_x() + b.get_width() / 2, b.get_height()),
                        ha="center", va="bottom", fontsize=9, color=TINTA, xytext=(0, 3),
                        textcoords="offset points")
        ax.margins(y=0.15)
    axes[1].yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f} mil €")
    _titulo(fig, "P1 · Utilização das contas por faixa etária",
            "Idade do cliente na data de cada movimento. Clientes contados por customer_id.",
            y=1.02)
    path = FIG_DIR / "p1_faixa_etaria.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def chart_p2(p2: pd.DataFrame, p2_tipo: pd.DataFrame) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]
    bars = ax.bar(p2["segmento"], p2["volume_por_cliente"].astype(float), color=AZUL, width=0.55)
    ax.set_title("Volume por cliente ativo\n(depósitos e transferências)")
    _grelha_y(ax)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f} mil €")
    for b, v in zip(bars, p2["volume_por_cliente"]):
        ax.annotate(eur(v), (b.get_x() + b.get_width() / 2, b.get_height()), ha="center",
                    va="bottom", fontsize=9, color=TINTA, xytext=(0, 3), textcoords="offset points")
    ax.margins(y=0.15)

    ax = axes[1]
    pv = (p2_tipo.pivot(index="segmento", columns="tipo_movimento", values="peso_no_segmento_pct")
          .reindex(ORDEM_SEGMENTO[::-1]).fillna(0).astype(float))
    left = [0.0] * len(pv)
    for tipo in ["Depósito", "Transferência", "Levantamento"]:
        vals = pv[tipo].tolist()
        ax.barh(pv.index, vals, left=left, color=COR[tipo], height=0.55, label=tipo,
                edgecolor="white", linewidth=1.5)
        for i, (l, v) in enumerate(zip(left, vals)):
            if v >= 12:
                ax.text(l + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=9,
                        color="white")
        left = [a + b for a, b in zip(left, vals)]
    ax.set_xlim(0, 100)
    ax.set_title("Peso de cada tipo no volume do segmento")
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.legend(ncol=3, loc="upper left", bbox_to_anchor=(0, -0.12), frameon=False, fontsize=9)
    _titulo(fig, "P2 · Volume por segmento de risco",
            "Segmento do cliente na data do movimento (\"como era\", SCD Tipo 2).", y=1.08)
    path = FIG_DIR / "p2_segmento_risco.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def chart_p3(df: pd.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(9, 3.6))
    meses = sorted(df["ano_mes"].unique())
    pos = {m: i for i, m in enumerate(meses)}
    for tipo in ["Depósito", "Transferência"]:
        d = df[df["tipo_movimento"] == tipo]
        comp, inc = d[d["mes_completo"]], d[~d["mes_completo"]]
        x = [pos[m] for m in comp["ano_mes"]]
        ax.plot(x, comp["volume"].astype(float) / 1e6, color=COR[tipo], linewidth=2,
                solid_capstyle="round", label=tipo)
        if len(inc) and len(comp):  # último mês incompleto: tracejado e marcado
            xs = [x[-1], pos[inc["ano_mes"].iloc[0]]]
            ys = [float(comp["volume"].iloc[-1]) / 1e6, float(inc["volume"].iloc[0]) / 1e6]
            ax.plot(xs, ys, color=COR[tipo], linewidth=1.5, linestyle=(0, (1, 2)))
            ax.plot(xs[-1], ys[-1], "o", color=COR[tipo], markersize=5,
                    markeredgecolor="white", markeredgewidth=1.5)
        ax.annotate(f"{tipo}", (x[-1], float(comp["volume"].iloc[-1]) / 1e6), xytext=(-6, 6),
                    textcoords="offset points", ha="right", fontsize=9, color=TINTA)
    step = max(1, len(meses) // 10)
    ax.set_xticks(range(0, len(meses), step), [meses[i] for i in range(0, len(meses), step)],
                  fontsize=8.5)
    ax.set_ylabel("Volume mensal (M€)")
    _grelha_y(ax)
    ultimo = df[~df["mes_completo"]]["ano_mes"]
    nota = "Pontilhado: último mês incompleto, não comparável." if len(ultimo) else None
    _titulo(fig, "P3 · Evolução mensal do volume de depósitos e transferências", nota)
    path = FIG_DIR / "p3_evolucao_mensal.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def chart_scd2(df: pd.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(8, 2.6))
    d = df.iloc[::-1]
    vals = d["diferenca"].astype(float)
    cores = [AZUL if v > 0 else VERMELHO if v < 0 else EIXO for v in vals]
    ax.barh(d["segmento"], vals, color=cores, height=0.5)
    ax.axvline(0, color=EIXO, linewidth=1)
    lim = max(abs(vals).max(), 1) * 1.5
    ax.set_xlim(-lim, lim)
    for i, v in enumerate(vals):
        txt = ("+" if v > 0 else "−" if v < 0 else "") + eur(abs(v))
        ax.text(v + (lim * 0.03 if v >= 0 else -lim * 0.03), i, txt, va="center",
                ha="left" if v >= 0 else "right", fontsize=9, color=TINTA)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v / 1000:+.0f} mil €".replace("+0", "0"))
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    _titulo(fig, "SCD Tipo 2 · Volume que muda de segmento (\"como é agora\" − \"como era\")",
            "Depósitos e transferências. Azul: o segmento ganha volume; vermelho: perde.")
    path = FIG_DIR / "scd2_como_era_como_e_agora.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


# ---------------------------------------------------------------------
# Resultados em markdown
# ---------------------------------------------------------------------
def _tabela(df: pd.DataFrame, colunas: dict[str, tuple[str, callable]]) -> str:
    cab = "| " + " | ".join(t for t, _ in colunas.values()) + " |"
    sep = "|" + "|".join("---" if i == 0 else "---:" for i in range(len(colunas))) + "|"
    linhas = ["| " + " | ".join(str(f(r[c])) for c, (_, f) in colunas.items()) + " |"
              for _, r in df.iterrows()]
    return "\n".join([cab, sep, *linhas])


def write_results(k: dict[str, pd.DataFrame], figuras: dict[str, str]) -> None:
    r = k["resumo"].iloc[0]
    ident = lambda v: v  # noqa: E731
    pct = lambda v: f"{num(v, 1)}%" if pd.notna(v) else "—"  # noqa: E731
    md = [
        "# Resultados dos KPIs",
        "",
        f"Gerado por `src/analytics/kpis.py` em {datetime.now():%Y-%m-%d %H:%M}, a partir do "
        "data warehouse (views do schema `analytics`). **Os números mudam se os dados de origem "
        "mudarem: volte a correr o script depois de cada carga.** A definição de cada KPI está em "
        "[`kpis.md`](kpis.md).",
        "",
        f"Período dos dados: {r['primeiro_movimento']} a {r['ultimo_movimento']}.",
        "",
        "## Resumo",
        "",
        "| KPI | Valor |", "|---|---:|",
        f"| Volume movimentado (todos os tipos) | {eur(r['volume_total'])} |",
        f"| Volume de depósitos e transferências | {eur(r['volume_dep_transf'])} |",
        f"| Número de movimentos | {num(r['movimentos'])} |",
        f"| Clientes ativos | {num(r['clientes_ativos'])} |",
        f"| Clientes na carteira (versão atual) | {num(r['clientes_carteira'])} |",
        f"| Taxa de clientes ativos | {pct(r['taxa_clientes_ativos_pct'])} |",
        f"| Valor médio por movimento | {eur(r['valor_medio_movimento'], 2)} |",
        f"| Movimentos por cliente ativo | {num(r['movimentos_por_cliente'], 1)} |",
        f"| Volume por cliente ativo | {eur(r['volume_por_cliente'])} |",
        "",
        "## P1 · Faixa etária",
        "",
        f"![P1](../figures/{figuras['p1']})",
        "",
        _tabela(k["p1_idade"], {
            "faixa_etaria": ("Faixa etária", lambda v: v.split(". ", 1)[1]),
            "movimentos": ("Movimentos", num), "clientes_ativos": ("Clientes ativos", num),
            "movimentos_por_cliente": ("Mov. por cliente", lambda v: num(v, 1)),
            "volume_por_cliente": ("Volume por cliente", eur),
            "peso_volume_pct": ("Peso no volume", pct)}),
        "",
        "## P1 · Distrito (10 com mais movimentos por cliente)",
        "",
        _tabela(k["p1_distrito"].head(10), {
            "distrito": ("Distrito", ident), "movimentos": ("Movimentos", num),
            "clientes_ativos": ("Clientes ativos", num),
            "movimentos_por_cliente": ("Mov. por cliente", lambda v: num(v, 1)),
            "volume_por_cliente": ("Volume por cliente", eur)}),
        "",
        "## P2 · Segmento de risco (depósitos e transferências)",
        "",
        f"![P2](../figures/{figuras['p2']})",
        "",
        _tabela(k["p2"], {
            "segmento": ("Segmento", ident), "volume": ("Volume", eur),
            "clientes_ativos": ("Clientes ativos", num),
            "volume_por_cliente": ("Volume por cliente", eur),
            "valor_medio_movimento": ("Valor médio", eur),
            "peso_volume_pct": ("Peso no volume", pct),
            "peso_transferencias_pct": ("Peso das transferências", pct)}),
        "",
        "## P3 · Evolução anual (depósitos e transferências)",
        "",
        f"![P3](../figures/{figuras['p3']})",
        "",
        _tabela(k["p3_anual"], {
            "ano": ("Ano", ident), "volume": ("Volume", eur), "movimentos": ("Movimentos", num),
            "clientes_ativos": ("Clientes ativos", num),
            "variacao_anual_pct": ("Variação anual", pct)}),
        "",
        "## SCD Tipo 2 · Como era vs como é agora",
        "",
        f"![SCD2](../figures/{figuras['scd2']})",
        "",
        _tabela(k["scd2"], {
            "segmento": ("Segmento", ident), "volume_como_era": ("Como era", eur),
            "volume_como_e_agora": ("Como é agora", eur),
            "diferenca": ("Diferença", eur)}),
        "",
    ]
    RESULTS_MD.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_MD.write_text("\n".join(md), encoding="utf-8")


def main() -> int:
    print("1. Views de KPIs (schema analytics)")
    create_views()
    print("2. Leitura dos KPIs")
    k = load_kpis()
    print("3. Gráficos")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _estilo()
    figuras = {
        "p1": chart_p1(k["p1_idade"]),
        "p2": chart_p2(k["p2"], k["p2_tipo"]),
        "p3": chart_p3(k["p3_mensal"]),
        "scd2": chart_scd2(k["scd2"]),
    }
    for f in figuras.values():
        print(f"   docs/figures/{f}")
    print("4. Resultados")
    write_results(k, figuras)
    print(f"   {RESULTS_MD.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
