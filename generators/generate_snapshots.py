
import pandas as pd

customers = pd.read_csv("data/source/customers.csv")
accounts = pd.read_csv("data/source/accounts.csv")

customers.to_csv(
    "data/snapshots/customers_snapshot_1.csv",
    index=False
)

# Cria uma cópia dos clientes atuais.
snapshot_2 = customers.copy()

# UPDATE: altera 20 clientes.
update_ids = snapshot_2.sample(20).index

snapshot_2.loc[update_ids, "district"] = "Lisboa"
snapshot_2.loc[update_ids, "risk_segment"] = "Alto"

# DELETE: seleciona 10 clientes sem contas associadas.
customers_with_accounts = accounts["customer_id"].unique()

customers_without_accounts = snapshot_2[
    ~snapshot_2["customer_id"].isin(customers_with_accounts)
]

delete_ids = customers_without_accounts.sample(10).index

snapshot_2 = snapshot_2.drop(delete_ids)

# INSERT: adiciona 2 novos clientes.
new_customers = pd.DataFrame([
    {
        "customer_id": "C900001",
        "name": "Cliente CDC 1",
        "birth_date": "1990-01-01",
        "district": "Porto",
        "risk_segment": "Baixo",
        "registration_date": "2025-01-01"
    },
    {
        "customer_id": "C900002",
        "name": "Cliente CDC 2",
        "birth_date": "1985-03-10",
        "district": "Braga",
        "risk_segment": "Médio",
        "registration_date": "2025-01-02"
    }
])

snapshot_2 = pd.concat(
    [snapshot_2, new_customers],
    ignore_index=True
)

snapshot_2.to_csv(
    "data/snapshots/customers_snapshot_2.csv",
    index=False
)

print("Snapshots gerados!")
print(f"Clientes atualizados: {len(update_ids)}")
print(f"Clientes removidos: {len(delete_ids)}")
print(f"Clientes inseridos: {len(new_customers)}")