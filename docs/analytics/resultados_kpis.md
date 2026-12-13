# Resultados dos KPIs

Gerado por `src/analytics/kpis.py` em 2026-12-13 18:29, a partir do data warehouse (views do schema `analytics`). **Os números mudam se os dados de origem mudarem: volte a correr o script depois de cada carga.** A definição de cada KPI está em [`kpis.md`](kpis.md).

Período dos dados: 2022-02-25 a 2026-12-12.

## Resumo

| KPI | Valor |
|---|---:|
| Volume movimentado (todos os tipos) | 403 144 553 € |
| Volume de depósitos e transferências | 338 680 712 € |
| Número de movimentos | 100 000 |
| Clientes ativos | 4 296 |
| Clientes na carteira (versão atual) | 4 992 |
| Taxa de clientes ativos | 86,1% |
| Valor médio por movimento | 4 031,45 € |
| Movimentos por cliente ativo | 23,3 |
| Volume por cliente ativo | 93 842 € |

## P1 · Faixa etária

![P1](../figures/p1_faixa_etaria.png)

| Faixa etária | Movimentos | Clientes ativos | Mov. por cliente | Volume por cliente | Peso no volume |
|---|---:|---:|---:|---:|---:|
| Menos de 30 | 14 947 | 690 | 21,7 | 87 382 € | 15,0% |
| 30 a 49 | 23 842 | 1 117 | 21,3 | 84 899 € | 23,5% |
| 50 ou mais | 61 211 | 2 653 | 23,1 | 93 486 € | 61,5% |

## P1 · Distrito (10 com mais movimentos por cliente)

| Distrito | Movimentos | Clientes ativos | Mov. por cliente | Volume por cliente |
|---|---:|---:|---:|---:|
| Porto | 5 418 | 216 | 25,1 | 102 706 € |
| Lisboa | 5 624 | 227 | 24,8 | 97 192 € |
| Beja | 5 979 | 245 | 24,4 | 100 686 € |
| Setúbal | 6 522 | 268 | 24,3 | 101 671 € |
| Viseu | 6 446 | 268 | 24,1 | 101 968 € |
| Braga | 5 624 | 237 | 23,7 | 95 139 € |
| Castelo Branco | 5 872 | 249 | 23,6 | 93 943 € |
| Santarém | 5 765 | 246 | 23,4 | 93 605 € |
| Bragança | 5 888 | 252 | 23,4 | 94 507 € |
| Vila Real | 5 925 | 255 | 23,2 | 92 903 € |

## P2 · Segmento de risco (depósitos e transferências)

![P2](../figures/p2_segmento_risco.png)

| Segmento | Volume | Clientes ativos | Volume por cliente | Valor médio | Peso no volume | Peso das transferências |
|---|---:|---:|---:|---:|---:|---:|
| Baixo | 272 572 998 € | 2 630 | 103 640 € | 5 247 € | 80,5% | 29,4% |
| Médio | 60 555 424 € | 1 256 | 48 213 € | 2 551 € | 17,9% | 50,2% |
| Alto | 5 552 290 € | 410 | 13 542 € | 755 € | 1,6% | 75,7% |

## P3 · Evolução anual (depósitos e transferências)

![P3](../figures/p3_evolucao_mensal.png)

| Ano | Volume | Movimentos | Clientes ativos | Variação anual |
|---|---:|---:|---:|---:|
| 2022.0 | 528 790 € | 140 | 92 | — |
| 2023.0 | 4 962 743 € | 1 202 | 510 | 838,5% |
| 2024.0 | 19 223 648 € | 4 660 | 1 313 | 287,4% |
| 2025.0 | 54 316 185 € | 13 351 | 2 477 | 182,5% |
| 2026.0 | 259 649 346 € | 63 697 | 4 267 | 378,0% |

## SCD Tipo 2 · Como era vs como é agora

![SCD2](../figures/scd2_como_era_como_e_agora.png)

| Segmento | Como era | Como é agora | Diferença |
|---|---:|---:|---:|
| Baixo | 272 572 998 € | 271 553 054 € | -1 019 944 € |
| Médio | 60 555 424 € | 60 436 463 € | -118 960 € |
| Alto | 5 552 290 € | 6 691 195 € | 1 138 905 € |
