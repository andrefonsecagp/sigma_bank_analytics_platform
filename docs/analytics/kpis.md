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

O segmento de risco e o distrito de um cliente mudam com o tempo. Por isso cada pergunta pode ler-se de duas formas, graças ao SCD Tipo 2: **"como era"** (o segmento na data do movimento) e **"como é agora"** (o segmento atual).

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

O teste `tests/test_kpis.py` verifica estas regras: a soma das partes é o total, os rácios correspondem às componentes, a leitura "como é agora" não cria nem perde volume, e os clientes ativos não são aditivos (a soma por faixa etária, 4 527, é maior do que o total, 4 364).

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

Números da execução de teste de 10/12/2026 (99 946 movimentos de 2022-01-03 a 2026-12-10). As tabelas completas e os gráficos estão em [`resultados_kpis.md`](resultados_kpis.md).

> **Atenção:** os dados de origem ainda vão ser corrigidos (distritos inválidos, seed nos geradores). Depois disso, corram `python -m src.analytics.kpis` e confirmem os números citados abaixo.

**Visão geral.** O banco movimentou 402,0 M€ em 99 946 movimentos de 4 364 clientes ativos. Isto corresponde a 87,3% da carteira de 5 000 clientes, ou seja, 13% dos clientes nunca movimentaram a conta. O valor médio é de 4 022 € por movimento.

**P1: idade.** As três faixas etárias usam as contas de forma muito parecida: 21 a 23 movimentos e 85 a 91 mil € por cliente ativo. Os clientes com 50 ou mais anos pesam 62% do volume, mas porque são mais (2 722 de 4 364 clientes ativos), não porque usem mais a conta. *Implicação:* a idade, por si só, não separa clientes mais ou menos ativos, e uma campanha por idade não teria base nestes dados. *Limitação:* o gerador de dados não cria nenhum padrão por idade, por isso este resultado reflete os dados simulados e não o comportamento real de clientes.

**P1: distrito.** A análise por distrito está afetada por valores inválidos nos dados de origem ("BejaPorto", "BragançaCoimbra"). Só é interpretável depois de o gerador ser corrigido.

**P2: segmento de risco.** É a pergunta com resultados mais claros:
- O segmento **Baixo** concentra 80,6% do volume de depósitos e transferências. Cada cliente movimenta 103 mil €, 7,8 vezes mais do que um cliente de risco Alto (13 mil €).
- O valor médio por movimento cai com o risco: 5 254 € (Baixo), 2 550 € (Médio), 750 € (Alto).
- O mix muda: no Baixo 60% do volume são depósitos; no **Alto 60% são transferências** e só 20% depósitos (contando todos os tipos de movimento; só entre depósitos e transferências, as transferências são 75% do volume do segmento Alto).

*Implicação:* o volume do banco depende de um segmento de baixo risco, o que é saudável. Os clientes de risco Alto movimentam pouco e sobretudo para fora (transferências), um padrão a vigiar em termos de risco de liquidez e de fraude.

**P3: evolução no tempo.** O volume de depósitos e transferências cresce todos os anos: de 0,7 M€ em 2022 para 257,8 M€ em 2026, com aumentos de 217% a 648% ao ano. Dezembro de 2026 está incompleto e o gráfico marca-o como tal. *Limitação:* este crescimento é sobretudo um efeito da forma como os dados foram gerados. As datas são sorteadas entre a abertura da conta e hoje, e as contas recentes acumulam movimentos nos últimos meses. Não deve ser lido como crescimento real do negócio.

**SCD Tipo 2: como era vs como é agora.** No cenário de teste, três clientes passaram de risco Baixo para Alto. Os 192 592 € dos movimentos antigos deles contam em Baixo "como era" e em Alto "como é agora". O total não muda. *Implicação:* um relatório que use só o segmento atual subestimaria o risco que o banco já assumiu no passado com clientes que hoje são de baixo risco, e o contrário. As duas leituras respondem a perguntas diferentes, e o data warehouse permite ambas.

**Até onde a solução responde ao problema.** O modelo responde às três perguntas com números consistentes e verificáveis, e mostra a diferença entre "como era" e "como é agora". As conclusões sobre idade e tempo estão limitadas pelos dados simulados. As conclusões sobre o segmento de risco são as mais sólidas. Possíveis evoluções: um gerador com padrões por idade e sazonalidade, uma tabela de factos de saldos diários (snapshot periódico) e alertas sobre o peso das transferências nos clientes de risco Alto.

---

## 5. Como executar

```bash
python -m src.pipeline --as-of 2026-12-10   # carregar o data warehouse
python -m src.analytics.kpis                # views, gráficos e resultados
python -m tests.test_kpis                   # verificar a consistência dos KPIs
```

Os gráficos ficam em `docs/figures/`:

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

**Erros e limitações conhecidas:** as views assumem que o pipeline já correu (sem dados, os gráficos ficam vazios e o teste falha na primeira verificação). As faixas etárias são fixas no SQL (30 e 50 anos). O último mês é marcado como incompleto e a sua variação mensal é apresentada como NULL, evitando comparações com períodos que ainda não terminaram.

