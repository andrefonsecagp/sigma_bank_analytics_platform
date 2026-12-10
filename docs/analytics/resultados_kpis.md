# Resultados dos KPIs

Gerado por `src/analytics/kpis.py` em 2026-12-10 21:03, a partir do data warehouse (views do schema `analytics`). **Os números mudam se os dados de origem mudarem: volte a correr o script depois de cada carga.** A definição de cada KPI está em [`kpis.md`](kpis.md).

Período dos dados: 2022-01-03 a 2026-12-10.

## Resumo

| KPI | Valor |
|---|---:|
| Volume movimentado (todos os tipos) | 401 986 892 € |
| Volume de depósitos e transferências | 338 272 073 € |
| Número de movimentos | 99 946 |
| Clientes ativos | 4 364 |
| Clientes na carteira (versão atual) | 5 000 |
| Taxa de clientes ativos | 87,3% |
| Valor médio por movimento | 4 022,04 € |
| Movimentos por cliente ativo | 22,9 |
| Volume por cliente ativo | 92 114 € |

## P1 · Faixa etária

![P1](../figures/p1_faixa_etaria.png)

| Faixa etária | Movimentos | Clientes ativos | Mov. por cliente | Volume por cliente | Peso no volume |
|---|---:|---:|---:|---:|---:|
| Menos de 30 | 15 120 | 710 | 21,3 | 84 919 € | 15,0% |
| 30 a 49 | 23 088 | 1 095 | 21,1 | 84 703 € | 23,1% |
| 50 ou mais | 61 738 | 2 722 | 22,7 | 91 456 € | 61,9% |

## P1 · Distrito (10 com mais movimentos por cliente)

| Distrito | Movimentos | Clientes ativos | Mov. por cliente | Volume por cliente |
|---|---:|---:|---:|---:|
| Leiria | 6 520 | 262 | 24,9 | 100 280 € |
| Viana do Castelo | 6 241 | 258 | 24,2 | 100 460 € |
| Vila Real | 6 317 | 265 | 23,8 | 96 353 € |
| Lisboa | 6 528 | 278 | 23,5 | 96 080 € |
| Faro | 6 155 | 264 | 23,3 | 94 074 € |
| Castelo Branco | 6 004 | 260 | 23,1 | 94 456 € |
| Santarém | 6 126 | 268 | 22,9 | 92 752 € |
| BragançaCoimbra | 6 045 | 264 | 22,9 | 92 109 € |
| Braga | 7 259 | 317 | 22,9 | 91 469 € |
| Viseu | 5 734 | 253 | 22,7 | 87 138 € |

## P2 · Segmento de risco (depósitos e transferências)

![P2](../figures/p2_segmento_risco.png)

| Segmento | Volume | Clientes ativos | Volume por cliente | Valor médio | Peso no volume | Peso das transferências |
|---|---:|---:|---:|---:|---:|---:|
| Baixo | 272 693 582 € | 2 647 | 103 020 € | 5 254 € | 80,6% | 29,0% |
| Médio | 59 768 143 € | 1 282 | 46 621 € | 2 550 € | 17,7% | 49,8% |
| Alto | 5 810 348 € | 438 | 13 266 € | 750 € | 1,7% | 75,2% |

## P3 · Evolução anual (depósitos e transferências)

![P3](../figures/p3_evolucao_mensal.png)

| Ano | Volume | Movimentos | Clientes ativos | Variação anual |
|---|---:|---:|---:|---:|
| 2022.0 | 666 513 € | 159 | 105 | — |
| 2023.0 | 4 983 614 € | 1 272 | 531 | 647,7% |
| 2024.0 | 17 947 926 € | 4 526 | 1 321 | 260,1% |
| 2025.0 | 56 839 866 € | 14 064 | 2 590 | 216,7% |
| 2026.0 | 257 834 154 € | 63 071 | 4 333 | 353,6% |

## SCD Tipo 2 · Como era vs como é agora

![SCD2](../figures/scd2_como_era_como_e_agora.png)

| Segmento | Como era | Como é agora | Diferença |
|---|---:|---:|---:|
| Baixo | 272 693 582 € | 272 500 990 € | -192 592 € |
| Médio | 59 768 143 € | 59 768 143 € | 0 € |
| Alto | 5 810 348 € | 6 002 940 € | 192 592 € |
