# Star Schema — Fact_Bank_Transaction

Modelação dimensional segundo os 4 passos de Kimball.

## 1. Processo de negócio

**Processo de negócio:** Movimento bancário numa conta de depósito (depósito, levantamento ou transferência).

**Origem:** Processo de Gestão de Depósitos, sistema Core Banking System, tabela `transactions` (ligada a `accounts`, `customers` e `agencies`).

**Porquê este processo:** Cada movimento tem um valor que, somado, dá o volume movimentado, uma data e uma conta, que pertence a um cliente (com idade, distrito e segmento de risco). As três questões de negócio são sobre este mesmo acontecimento, por isso um único star schema responde a todas:

| Questão | Agrupa por |
|---|---|
| **P1** Quais os perfis de clientes (idade e distrito) que mais utilizam as suas contas? | Dim_Customer (idade, distrito) |
| **P2** Que segmentos de risco apresentam maior volume de depósitos e transferências? | Dim_Customer (segmento de risco), Dim_Transaction_Type |
| **P3** Como evolui o volume de depósitos e transferências ao longo do tempo? | Dim_Time, Dim_Transaction_Type |

```
transactions  →  accounts  →  customers (risk_segment)
                          →  agencies
```

## 2. Granularidade

**Grão:** uma linha por movimento bancário numa conta, registado no Core Banking System (um `transaction_id` = uma linha).

### Alternativas consideradas

| Alternativa | Porque não foi escolhida |
|---|---|
| Uma linha por conta por dia | Perde o detalhe de cada movimento (número de movimentos, valor individual, valor médio por movimento). |
| Uma linha por cliente por mês | Perde também o dia e a conta, e cria ambiguidade quando o cliente muda de segmento de risco a meio do mês (a que versão do cliente pertence a linha?). |

**Justificação:** é o grão mais fino disponível na origem. A partir dele podem calcular-se todas as agregações (por dia, mês, conta, cliente), mas o contrário não é possível. O grão fino garante também a correta associação à versão do cliente (SCD Tipo 2), porque cada movimento tem uma data exata.

**Consequências:** a tabela tem tantas linhas como movimentos na origem (100 000 na execução atual). Saldos não podem ser obtidos diretamente desta tabela.

### Casos-limite

| Caso | Regra |
|---|---|
| Transferência entre duas contas do Sigma Bank | Num sistema real seriam duas linhas, coerente com o grão "um movimento numa conta": uma saída na conta de origem e uma entrada na conta de destino. **Limitação da origem:** cada transferência tem uma única conta e não indica o sentido (entrada ou saída) nem a conta de destino. O sentido das transferências fica **indeterminado**: o volume (soma dos valores) é calculável, mas o fluxo líquido (entradas − saídas) não. |
| Estorno (anulação de um movimento por engano) | Num sistema real, seria um novo movimento com sentido inverso, numa linha própria: o grão mantém-se. **Limitação da origem:** não há um tipo "estorno" e todos os valores são positivos, sem sentido. Um estorno registado como novo movimento **somaria** ao volume em vez de o anular. Se a origem apagar o movimento original, o merge remove o facto. |
| Movimento que desaparece da origem | O merge da fact table remove o facto correspondente quando o `transaction_id` deixa de existir na Staging. |
| Cliente removido da origem | A versão corrente do cliente é fechada na `Dim_Customer` (SCD Tipo 2); os factos históricos mantêm a ligação à versão válida na data do movimento. |
| Cliente muda de segmento de risco (ver também secção 3) | O movimento fica associado à versão do cliente válida na data do movimento ("como era"). A versão atual ("como é agora") obtém-se pela versão corrente do cliente (SCD Tipo 2). |

## 3. Dimensões

As dimensões descrevem o contexto de cada movimento e permitem filtrar e agrupar as medidas. Cada "por…" das questões de negócio corresponde a uma dimensão.

| Dimensão | Responsável | Chave substituta | Chave de negócio | Principais atributos | Permite analisar o volume… |
|---|---|---|---|---|---|
| Dim_Customer | André Figueira (partilhada) | `customer_sk` | `customer_id` | nome, data de nascimento, distrito, segmento de risco | por segmento de risco (P2), distrito e idade (P1) |
| Dim_Time | André Figueira (partilhada) | `date_sk` | `full_date` | dia, mês, trimestre, ano | por dia, mês, ano (P3) |
| Dim_Agency | André Figueira (partilhada) | `agency_sk` | `agency_id` | nome, distrito, região | por agência, distrito, região |
| Dim_Transaction_Type | Liliana Vieira | `transaction_type_sk` | `transaction_type` | tipo de movimento | por tipo (Depósito, Levantamento, Transferência): filtra depósitos e transferências (P2, P3) |
| Dim_Account | Liliana Vieira | `account_sk` | `account_id` | tipo de conta, data de abertura | por tipo de conta (Corrente, Poupança) |

**Idade (P1):** não é guardada na Dim_Customer, porque muda todos os dias. Calcula-se na consulta a partir da data de nascimento e da data do movimento (idade do cliente quando fez o movimento), e agrupa-se em faixas: menos de 30, 30 a 49, 50 ou mais.

**Hierarquias:**
- Dim_Time: dia → mês → trimestre → ano
- Dim_Agency: agência → distrito → região

**Dimensão degenerada:** o `transaction_id` fica diretamente na tabela de factos, sem tabela de dimensão própria, porque não tem atributos descritivos (uma tabela só com o identificador não acrescentaria informação). É também a chave primária da fact table e serve para:
- rastreabilidade (ligar cada facto ao movimento original na origem);
- merge (identificar movimentos novos, alterados e removidos na origem).

**Ligação à origem:** o movimento (`transactions`) não tem diretamente o cliente nem a agência; estes obtêm-se através da conta:

```
transactions.account_id → accounts.customer_id → Dim_Customer (versão válida na data do movimento)
transactions.account_id → accounts.agency_id   → Dim_Agency
```

## 4. Factos

**Tipo de tabela de factos:** transacional (uma linha por acontecimento, registada quando o movimento ocorre).

### Medidas guardadas na tabela

| Medida | Unidade | Origem | Aditividade |
|---|---|---|---|
| `amount` | € | `transactions.amount` | **Aditiva**: pode somar-se por todas as dimensões (cliente, segmento, tempo, agência, tipo de movimento, conta) |

### Medidas derivadas (calculadas nas consultas)

| Medida | Regra de cálculo | Aditividade | Componentes aditivas |
|---|---|---|---|
| Volume movimentado | `SUM(amount)` | Aditiva em todas as dimensões (cliente, tempo, agência, tipo de movimento, conta) | `amount` |
| Número de movimentos | `COUNT(*)` (cada linha é um movimento) | Aditiva em todas as dimensões (cliente, tempo, agência, tipo de movimento, conta) | linhas da tabela |
| Valor médio por movimento | `SUM(amount) / COUNT(*)` | **Não aditiva**: nunca se somam ou fazem médias de médias | `amount`, número de movimentos |
| Peso de um segmento no volume total (%) | `SUM(amount)` do segmento / `SUM(amount)` total | **Não aditiva** | `amount` |
| Clientes ativos | `COUNT(DISTINCT customer_id)` | **Não aditiva**: um cliente com movimentos em vários meses ou tipos contaria várias vezes se se somasse | — |
| Movimentos por cliente (P1) | `COUNT(*) / COUNT(DISTINCT customer_id)` | **Não aditiva** | número de movimentos, clientes ativos |
| Volume por cliente (P1, P2) | `SUM(amount) / COUNT(DISTINCT customer_id)` | **Não aditiva** | `amount`, clientes ativos |
| Variação anual do volume (P3, %) | (volume do ano − volume do ano anterior) / volume do ano anterior | **Não aditiva**: calcula-se de novo em cada nível de tempo | `amount` de cada ano |

Os clientes contam-se pela chave de negócio (`customer_id`) e não pela `customer_sk`: com SCD Tipo 2, o mesmo cliente pode ter várias versões e seria contado mais do que uma vez.

**Exemplo ilustrativo com cinco movimentos:**

| Segmento | Volume | Nº movimentos | Valor médio |
|---|---|---|---|
| Médio | 4 403,37 € | 2 | 2 201,69 € |
| Baixo | 12 909,26 € | 3 | 4 303,09 € |
| **Total** | **17 312,63 €** | **5** | **3 462,53 €** |

O volume total é a soma dos volumes dos segmentos (medida aditiva). O valor médio total **não** é a soma das médias (2 201,69 + 4 303,09 = 6 504,78 €), mas sim 17 312,63 ÷ 5 = 3 462,53 € (medida não aditiva).

### Medidas semi-aditivas
Esta tabela não tem medidas semi-aditivas. O **saldo** de uma conta seria semi-aditivo (pode somar-se entre contas, mas não ao longo do tempo) e pertenceria a outro tipo de tabela de factos (snapshot periódico por conta e dia), fora do âmbito deste star schema.

## 5. Dicionário de dados do data warehouse (schema `gold`)

PK: chave primária. FK: chave estrangeira. SK: surrogate key. BK: business key. Todas as colunas são obrigatórias (`NOT NULL`).

### fact_bank_transaction

| Coluna | Tipo | Chave | Significado | Origem / regra |
|---|---|---|---|---|
| `transaction_id` | text | PK (dimensão degenerada) | Identificador do movimento | `stg_transactions.transaction_id` |
| `date_sk` | integer | FK → `dim_time` | Data do movimento | `transaction_date` = `full_date` |
| `customer_sk` | integer | FK → `dim_customer` | Versão do cliente válida na data do movimento | conta → `customer_id`, com `transaction_date` entre `valid_from` e `valid_to` |
| `agency_sk` | integer | FK → `dim_agency` | Agência da conta | conta → `agency_id` |
| `account_sk` | integer | FK → `dim_account` | Conta do movimento | `account_id` |
| `transaction_type_sk` | smallint | FK → `dim_transaction_type` | Tipo de movimento | `transaction_type` |
| `amount` | numeric(12,2) | — | Valor do movimento, em euros | `stg_transactions.amount` |

### dim_customer (uma linha por versão de cliente)

| Coluna | Tipo | Chave | SCD | Significado | Origem / regra |
|---|---|---|---|---|---|
| `customer_sk` | integer | PK, SK | — | Versão do cliente | Gerada (IDENTITY) |
| `customer_id` | text | BK | — | Identificador do cliente | `stg_customers.customer_id` |
| `name` | text | — | Tipo 1 | Nome | `stg_customers.name` |
| `birth_date` | date | — | Tipo 1 | Data de nascimento | `stg_customers.birth_date` |
| `registration_date` | date | — | Tipo 1 | Data de registo no banco | `stg_customers.registration_date` |
| `district` | text | — | Tipo 2 | Distrito | `stg_customers.district` |
| `risk_segment` | text | — | Tipo 2 | Baixo, Médio ou Alto | `stg_customers.risk_segment` |
| `valid_from` | date | — | — | Primeiro dia da versão (inclusive) | 1900-01-01 na primeira versão; depois, a data de referência da execução |
| `valid_to` | date | — | — | Último dia da versão (inclusive) | 9999-12-31 na versão corrente |
| `current_flag` | boolean | — | — | Versão corrente | No máximo uma por cliente (`ux_dim_customer_current`) |

### dim_time (uma linha por dia)

| Coluna | Tipo | Chave | Significado |
|---|---|---|---|
| `date_sk` | integer | PK, SK | Data no formato AAAAMMDD |
| `full_date` | date | BK (única) | Data do calendário |
| `day` | smallint | — | Dia do mês |
| `day_of_week` | smallint | — | 1 (segunda) a 7 (domingo) |
| `day_name` | text | — | Nome do dia |
| `is_weekend` | boolean | — | Sábado ou domingo |
| `month` | smallint | — | Mês, 1 a 12 |
| `month_name` | text | — | Nome do mês |
| `year_month` | text | — | Ano e mês (2026-12) |
| `quarter` | smallint | — | Trimestre, 1 a 4 |
| `year` | smallint | — | Ano |

A `dim_time` é gerada pelo data warehouse a partir do intervalo de datas dos movimentos; não vem da origem.

### dim_agency (uma linha por agência)

| Coluna | Tipo | Chave | SCD | Significado | Origem |
|---|---|---|---|---|---|
| `agency_sk` | integer | PK, SK | — | Agência | Gerada (IDENTITY) |
| `agency_id` | integer | BK (única) | — | Identificador da agência | `stg_agencies.agency_id` |
| `agency_name` | text | — | Tipo 1 | Nome | `stg_agencies.agency_name` |
| `district` | text | — | Tipo 1 | Distrito da agência | `stg_agencies.district` |
| `region` | text | — | Tipo 1 | Norte, Centro ou Sul | `stg_agencies.region` |
| `opening_date` | date | — | Tipo 1 | Data de abertura | `stg_agencies.opening_date` |

### dim_account (uma linha por conta)

| Coluna | Tipo | Chave | SCD | Significado | Origem |
|---|---|---|---|---|---|
| `account_sk` | integer | PK, SK | — | Conta | Gerada (IDENTITY) |
| `account_id` | text | BK (única) | — | Identificador da conta | `stg_accounts.account_id` |
| `account_type` | text | — | Tipo 1 | Corrente ou Poupança | `stg_accounts.account_type` |
| `opening_date` | date | — | Tipo 1 | Data de abertura | `stg_accounts.opening_date` |

### dim_transaction_type (uma linha por tipo)

| Coluna | Tipo | Chave | Significado | Origem |
|---|---|---|---|---|
| `transaction_type_sk` | smallint | PK, SK | Tipo de movimento | Gerada (IDENTITY) |
| `transaction_type` | text | BK (única) | Depósito, Levantamento ou Transferência | Valores distintos de `stg_transactions.transaction_type` |

**Relações:** cada dimensão liga à tabela de factos por 1 : N, através da surrogate key. O diagrama está em [`er_diagrams.md`](er_diagrams.md).

## 6. Código

Caminhos a partir de `sql/`. Os ficheiros `gold/` são executados pelo pipeline (`src/pipeline.py`), pela ordem definida em `src/config.py`.

| Ficheiro | Responsabilidade | Entradas | Saídas | Dependências |
|---|---|---|---|---|
| `gold/01_dim_account.sql` | Cria a dimensão conta, se não existir | — | `gold.dim_account` | — |
| `gold/02_dim_transaction_type.sql` | Cria a dimensão tipo de movimento, se não existir | — | `gold.dim_transaction_type` | — |
| `gold/03_fact_bank_transaction.sql` | Cria a tabela de factos e os índices, se não existirem | — | `gold.fact_bank_transaction` | As 5 dimensões criadas |
| `gold/04_load_dim_account.sql` | Insere contas novas e substitui valores alterados (SCD Tipo 1) | `stg.stg_accounts` | `gold.dim_account` | 01 |
| `gold/05_load_dim_transaction_type.sql` | Insere os tipos que ainda não existem | `stg.stg_transactions` | `gold.dim_transaction_type` | 02 |
| `gold/06_merge_fact_bank_transaction.sql` | Procura as surrogate keys e faz o merge dos factos: remove, atualiza e insere | `stg.stg_transactions`, `stg.stg_accounts`, as 5 dimensões | `gold.fact_bank_transaction` | 03 e o carregamento das 5 dimensões |
| `analytics/01_p1_perfis_clientes.sql` | P1, por faixa etária e por distrito | `gold.*` | Resultado da consulta | Pipeline executado |
| `analytics/02_p2_segmentos_risco.sql` | P2, por segmento e tipo de movimento | `gold.*` | Resultado da consulta | Pipeline executado |
| `analytics/03_p3_evolucao_tempo.sql` | P3, por mês e por ano | `gold.*` | Resultado da consulta | Pipeline executado |
| `analytics/04_scd2_como_era_como_e_agora.sql` | "Como era" e "como é agora", e as versões dos clientes que mudaram | `gold.*` | Resultado da consulta | Pipeline executado, com o snapshot 2 aplicado para haver diferenças |

**Decisões de implementação:**
- O merge compara pelo `transaction_id` e só escreve quando algum valor mudou (`IS DISTINCT FROM`). Por isso, uma segunda execução sem alterações na origem não escreve nada.
- Um movimento removido da origem é apagado dos factos. As contas e os tipos de movimento mantêm-se nas dimensões.

**Tratamento de erros no merge dos factos:**

| Situação | O que acontece |
|---|---|
| `stg.stg_transactions` vazia | O merge é cancelado e nada é alterado. Sem esta verificação, todos os factos seriam apagados. |
| Um movimento encontra mais de uma versão do mesmo cliente | O merge é cancelado, porque quebraria o grão. |
| Um movimento não tem correspondência numa dimensão | É emitido um aviso e o movimento não é carregado. |

**Limitação conhecida:** se um movimento já carregado deixar de ter correspondência nas dimensões, mas continuar na origem, o facto mantém os valores anteriores e só é emitido o aviso.

### Como correr as consultas

Depois de executar o pipeline, a partir da raiz do repositório:

```bash
docker compose cp sql/analytics dw-db:/tmp
docker compose exec dw-db sh -c "psql -U sigma -d sigma_dw -P pager=off -f /tmp/analytics/01_p1_perfis_clientes.sql"
docker compose exec dw-db sh -c "psql -U sigma -d sigma_dw -P pager=off -f /tmp/analytics/02_p2_segmentos_risco.sql"
docker compose exec dw-db sh -c "psql -U sigma -d sigma_dw -P pager=off -f /tmp/analytics/03_p3_evolucao_tempo.sql"
docker compose exec dw-db sh -c "psql -U sigma -d sigma_dw -P pager=off -f /tmp/analytics/04_scd2_como_era_como_e_agora.sql"
```

## 7. Limitações dos dados atuais

Com base nos resultados gerados em 14/12/2026:

| Questão | O que os dados mostram | Limitação |
|---|---|---|
| P1 | As faixas etárias apresentam utilização semelhante: entre 21,3 e 23,1 movimentos por cliente ativo e entre 84 899 € e 93 486 € de volume por cliente. | O gerador não cria um padrão específico por idade; os resultados não demonstram diferenças reais de comportamento por faixa etária. |
| P2 | O volume por cliente ativo é de 103 640 € no segmento Baixo, 48 213 € no Médio e 13 542 € no Alto. | Os resultados refletem os padrões definidos nos dados sintéticos e não devem ser generalizados para clientes reais. |
| P3 | O volume anual de depósitos e transferências passa de cerca de 0,53 M€ em 2022 para 259,65 M€ em 2026. | O crescimento é influenciado pela forma como as datas dos movimentos são geradas entre a abertura da conta e a data atual; não deve ser interpretado como crescimento real do negócio. |

Na execução atual, os distritos aparecem com valores separados e legíveis nos resultados. Ainda assim, a análise por distrito deve ser interpretada como análise de dados sintéticos.
