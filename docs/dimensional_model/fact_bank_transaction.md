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
| Estorno (anulação de um movimento por engano) | Regista-se um novo movimento com sentido inverso; a linha original mantém-se, e o total líquido dá zero. |
| Movimento que desaparece da origem | O merge da fact table remove o facto correspondente quando o `transaction_id` deixa de existir na Staging. |
| Cliente removido da origem | A versão corrente do cliente é fechada na `Dim_Customer` (SCD Tipo 2); os factos históricos mantêm a ligação à versão válida na data do movimento. |
| Cliente muda de segmento de risco (ver também secção 3) | O movimento fica associado à versão do cliente válida na data do movimento ("como era"). A versão atual ("como é agora") obtém-se pela versão corrente do cliente (SCD Tipo 2). |

## 3. Dimensões

As dimensões descrevem o contexto de cada movimento e permitem filtrar e agrupar as medidas. Cada "por…" das questões de negócio corresponde a uma dimensão.

| Dimensão | Responsável | Chave substituta | Chave de negócio | Principais atributos | Permite analisar o volume… |
|---|---|---|---|---|---|
| Dim_Customer | Elemento 3 (partilhada) | `customer_sk` | `customer_id` | nome, data de nascimento, distrito, segmento de risco | por segmento de risco (P2), distrito e idade (P1) |
| Dim_Time | Elemento 3 (partilhada) | `date_sk` | `full_date` | dia, mês, trimestre, ano | por dia, mês, ano (P3) |
| Dim_Agency | Elemento 3 (partilhada) | `agency_sk` | `agency_id` | nome, distrito, região | por agência, distrito, região |
| Dim_Transaction_Type | Elemento 4 | `transaction_type_sk` | `transaction_type` | tipo de movimento | por tipo (Depósito, Levantamento, Transferência): filtra depósitos e transferências (P2, P3) |
| Dim_Account | Elemento 4 | `account_sk` | `account_id` | tipo de conta, data de abertura | por tipo de conta (Corrente, Poupança) |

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
| Volume movimentado | `SUM(amount)` | Aditiva | `amount` |
| Número de movimentos | `COUNT(*)` (cada linha é um movimento) | Aditiva | linhas da tabela |
| Valor médio por movimento | `SUM(amount) / COUNT(*)` | **Não aditiva**: nunca se somam ou fazem médias de médias | `amount`, número de movimentos |
| Peso de um segmento no volume total (%) | `SUM(amount)` do segmento / `SUM(amount)` total | **Não aditiva** | `amount` |
| Clientes ativos | `COUNT(DISTINCT customer_id)` | **Não aditiva**: um cliente com movimentos em vários meses ou tipos contaria várias vezes se se somasse | — |
| Movimentos por cliente (P1) | `COUNT(*) / COUNT(DISTINCT customer_id)` | **Não aditiva** | número de movimentos, clientes ativos |
| Volume por cliente (P1, P2) | `SUM(amount) / COUNT(DISTINCT customer_id)` | **Não aditiva** | `amount`, clientes ativos |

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

## 5. Limitações dos dados atuais

Com base nos resultados gerados em 14/12/2026:

| Questão | O que os dados mostram | Limitação |
|---|---|---|
| P1 | As faixas etárias apresentam utilização semelhante: entre 21,3 e 23,1 movimentos por cliente ativo e entre 84 899 € e 93 486 € de volume por cliente. | O gerador não cria um padrão específico por idade; os resultados não demonstram diferenças reais de comportamento por faixa etária. |
| P2 | O volume por cliente ativo é de 103 640 € no segmento Baixo, 48 213 € no Médio e 13 542 € no Alto. | Os resultados refletem os padrões definidos nos dados sintéticos e não devem ser generalizados para clientes reais. |
| P3 | O volume anual de depósitos e transferências passa de cerca de 0,53 M€ em 2022 para 259,65 M€ em 2026. | O crescimento é influenciado pela forma como as datas dos movimentos são geradas entre a abertura da conta e a data atual; não deve ser interpretado como crescimento real do negócio. |

Na execução atual, os distritos aparecem com valores separados e legíveis nos resultados. Ainda assim, a análise por distrito deve ser interpretada como análise de dados sintéticos.
