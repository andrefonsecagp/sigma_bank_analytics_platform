# KPIs e análise (Elemento 4 — KPI + SQL)

Definição dos KPIs, implementação em SQL, visualizações e interpretação dos resultados. Responde às secções 2.1, 3.2 e 7 do enunciado.

- Views: [`sql/analytics/10_kpi_views.sql`](../../sql/analytics/10_kpi_views.sql), no schema `analytics`
- Script: [`src/analytics/kpis.py`](../../src/analytics/kpis.py), que cria as views e gera os gráficos e os resultados
- Resultados com os números atuais: [`resultados_kpis.md`](resultados_kpis.md), gerado automaticamente
- Teste: [`tests/test_kpis.py`](../../tests/test_kpis.py)

---

## 1. Problema de negócio e perguntas

O Sigma Bank tem os movimentos dos clientes no sistema operacional, mas não consegue responder de forma consistente a três perguntas de gestão:

| | Pergunta | Para que serve |
|---|---|---|
| **P1** | Que perfis de cliente (idade e distrito) mais usam as contas? | Orientar campanhas e a oferta de produtos por perfil |
| **P2** | Que segmentos de risco têm maior volume de depósitos e transferências? | Perceber de onde vem o volume e se o risco está concentrado |
| **P3** | Como evolui esse volume ao longo do tempo? | Acompanhar o crescimento e detetar quebras |

O segmento de risco e o distrito de um cliente mudam com o tempo. Por isso cada pergunta pode ler-se de duas formas, graças ao SCD Tipo 2: **"como era"** (o segmento/distrito na data do movimento) e **"como é agora"** (o segmento/distrito atual).

---

## 2. Catálogo de KPIs

Todos os KPIs saem da tabela de factos `gold.fact_bank_transaction` (grão: um movimento numa conta), através da view-base `analytics.v_movimento`.

| KPI | Pergunta | Fórmula | Unidade | Aditividade | Componentes aditivas |
|---|---|---|---|---|---|
| Volume movimentado | P1, P2, P3 | `SUM(amount)` | € | **Aditiva** em todas as dimensões | — |
| Número de movimentos | P1, P2, P3 | `COUNT(*)` | movimentos | **Aditiva** em todas as dimensões | — |
| Clientes ativos | P1, P2, P3 | `COUNT(DISTINCT customer_id)` | clientes | **Não aditiva**: o mesmo cliente aparece em vários meses, tipos, faixas ou segmentos | — |
| Taxa de clientes ativos | resumo | clientes ativos ÷ clientes na carteira | % | **Não aditiva** | clientes ativos, clientes na carteira |
| Valor médio por movimento | P1, P2 | volume ÷ movimentos | € | **Não aditiva** | volume, movimentos |
| Movimentos por cliente ativo | P1 | movimentos ÷ clientes ativos | movimentos | **Não aditiva** | movimentos, clientes ativos |
| Volume por cliente ativo | P1, P2 | volume ÷ clientes ativos | € | **Não aditiva** | volume, clientes ativos |
| Peso no volume | P1, P2 | volume do grupo ÷ volume total | % | **Não aditiva** (somam 100% dentro de um nível) | volume |
| Peso das transferências | P2 | volume de transferências ÷ volume do segmento | % | **Não aditiva** | volume por tipo |
| Variação mensal / anual | P3 | (volume − volume anterior) ÷ volume anterior | % | **Não aditiva** | volume |
| Volume reclassificado (SCD2) | P2 | volume "como é agora" − volume "como era" | € | **Aditiva** entre segmentos (as diferenças anulam-se) | volume |

**Regras que as views respeitam:**
1. Os rácios são **recalculados** a partir das componentes aditivas em cada nível de agregação. Nunca se somam nem se faz a média deles. Por exemplo, o volume por cliente do banco não é a média dos volumes por cliente dos segmentos.
2. Os clientes contam-se pelo `customer_id` (business key), não pelo `customer_sk`. Um cliente com duas versões SCD2 é um só cliente.
3. A tabela de factos não tem medidas semi-aditivas. O saldo seria uma, mas está fora do âmbito deste star schema.

O teste `tests/test_kpis.py` verifica a consistência das agregações, dos rácios, da leitura "como é agora" e da não aditividade dos clientes ativos, sem depender de valores fixos de uma execução anterior.

---

## 3. Views (schema `analytics`)

| View | Conteúdo |
|---|---|
| `v_movimento` | Base: um movimento por linha, com segmento e distrito "como era" e "como é agora", faixa etária na data do movimento, tipo, agência e conta |
| `kpi_resumo` | Os números de topo, numa linha |
| `kpi_p1_faixa_etaria` | P1 por faixa etária (menos de 30, 30 a 49, 50 ou mais) |
| `kpi_p1_distrito` | P1 por distrito ("como era") |
| `kpi_p2_segmento` | P2 por segmento de risco, só depósitos e transferências |
| `kpi_p2_segmento_tipo` | Mix de tipos de movimento dentro de cada segmento |
| `kpi_p3_mensal` | P3 por mês e tipo, com variação mensal e indicação de mês incompleto |
| `kpi_p3_anual` | P3 por ano, com variação anual |
| `kpi_scd2_segmento` | "Como era" vs "como é agora" por segmento |
| `kpi_scd2_clientes_alterados` | Cada versão dos clientes que mudaram, com os seus movimentos |

As views não guardam dados. Cada consulta recalcula os KPIs a partir dos factos, por isso estão sempre de acordo com a última execução do pipeline.

---

## 4. Resultados e interpretação

Resultados da execução gerada em **14/12/2026 às 11:32**, com 100 000 movimentos entre 25/02/2022 e 12/12/2026. Os valores completos e os gráficos estão em [`resultados_kpis.md`](resultados_kpis.md). Os números abaixo correspondem a essa execução e podem mudar após nova carga de dados.

**Visão geral.** O banco registou 403,1 M€ em movimentos (338,7 M€ em depósitos e transferências), distribuídos por 100 000 movimentos e 4 296 clientes ativos. A carteira atual tem 4 992 clientes, pelo que a taxa de clientes ativos é 86,1%. O valor médio é 4 031,45 € por movimento.

**P1: idade.** As três faixas etárias apresentam utilização relativamente semelhante: entre 21,3 e 23,1 movimentos por cliente ativo e entre 84 899 € e 93 486 € de volume por cliente. Os clientes com 50 ou mais anos representam 61,5% do volume. *Implicação:* a idade, por si só, não evidencia diferenças expressivas na frequência de utilização. *Limitação:* o gerador de dados não cria um padrão específico por idade, pelo que este resultado reflete os dados simulados e não o comportamento real de clientes.

**P1: distrito.** Os resultados atuais apresentam nomes de distritos separados e legíveis. A análise pode ser consultada na tabela de distrito em [`resultados_kpis.md`](resultados_kpis.md), mas continua limitada pelo carácter sintético dos dados.

**P2: segmento de risco.** O segmento **Baixo** concentra 80,5% do volume de depósitos e transferências. O volume por cliente ativo é 103 640 € no Baixo, 48 213 € no Médio e 13 542 € no Alto. O valor médio por movimento é 5 247 € (Baixo), 2 551 € (Médio) e 755 € (Alto). O peso das transferências no volume do segmento é 29,4% no Baixo, 50,2% no Médio e 75,7% no Alto.

*Implicação:* nos dados simulados, o volume está concentrado no segmento de risco Baixo, enquanto o peso relativo das transferências aumenta nos segmentos de risco mais elevado. Este padrão pode justificar análise adicional, mas não permite concluir, por si só, que existam saídas líquidas de dinheiro ou fraude: a origem não identifica o sentido das transferências nem a conta de destino.

**P3: evolução no tempo.** O volume anual de depósitos e transferências passa de cerca de 0,53 M€ em 2022 para 259,65 M€ em 2026. A variação anual foi 838,5% em 2023, 287,4% em 2024, 182,5% em 2025 e 378,0% em 2026. *Limitação:* este crescimento é influenciado pela forma como os dados foram gerados. As datas são sorteadas entre a abertura da conta e a data atual, pelo que não deve ser interpretado como crescimento real do negócio.

**SCD Tipo 2: como era vs como é agora.** Na execução atual, a reclassificação do volume de depósitos e transferências apresenta as seguintes diferenças entre o segmento histórico e o segmento atual: Baixo −1 283 466 €, Médio −60 243 € e Alto +1 343 709 €. As diferenças entre segmentos anulam-se, mantendo o volume total. Isto demonstra que as duas leituras respondem a perguntas diferentes: o segmento válido na data do movimento ("como era") e o segmento atual do cliente ("como é agora").

**Até onde a solução responde ao problema.** O modelo responde às três perguntas com números consistentes e verificáveis, e mostra a diferença entre "como era" e "como é agora". As conclusões sobre idade e tempo estão limitadas pelos dados simulados. Os resultados por segmento de risco são os mais diferenciadores nesta execução. Possíveis evoluções: um gerador com padrões por idade e sazonalidade, uma tabela de factos de saldos diários (snapshot periódico) e análise adicional dos tipos de movimento.

---

## 5. Como executar

A execução recomendada usa Docker Compose, sem exigir Python instalado localmente:

```bash
# Gerar/atualizar os KPIs, gráficos e resultados
docker compose --profile tools run --rm tools python -m src.analytics.kpis
```

O pipeline ETL deve ter sido executado antes da geração dos KPIs. Os gráficos ficam em `docs/figures/` e os resultados em `docs/analytics/resultados_kpis.md`.

| Ficheiro | Mostra |
|---|---|
| `p1_faixa_etaria.png` | Movimentos e volume por cliente ativo, por faixa etária |
| `p2_segmento_risco.png` | Volume por cliente e mix de tipos, por segmento de risco |
| `p3_evolucao_mensal.png` | Volume mensal de depósitos e de transferências |
| `scd2_como_era_como_e_agora.png` | Volume que muda de segmento entre "como era" e "como é agora" |

---

## 6. Código (enunciado, 8.2)

| Ficheiro | Responsabilidade | Entradas | Saídas | Dependências |
|---|---|---|---|---|
| `sql/analytics/10_kpi_views.sql` | Definição dos KPIs em SQL | `gold.*` | views `analytics.*` | star schema carregado |
| `src/analytics/kpis.py` | Cria as views, lê os KPIs, desenha os gráficos e escreve os resultados | views `analytics.*` | `docs/figures/*.png`, `docs/analytics/resultados_kpis.md` | pandas, matplotlib, `src/config.py`, `src/db.py` |
| `tests/test_kpis.py` | Consistência dos KPIs (aditividade, totais, SCD2) | views `analytics.*`, `gold.*` | relatório OK/FALHA | — |

**Erros e limitações conhecidas:** as views assumem que o pipeline já correu (sem dados, os gráficos ficam vazios e o teste falha na primeira verificação). As faixas etárias são fixas no SQL (30 e 50 anos). O último mês é marcado como incompleto, mas a sua variação mensal continua calculada na view: não deve ser usada para comparação.
