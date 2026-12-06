import pandas as pd

customers = pd.read_csv(
    "data/source/customers.csv"
)

customers.to_csv(
    "data/snapshots/customers_snapshot_1.csv",
    index=False
)

#Cria uma cópia exata dos clientes atuais.

snapshot_2 = customers.copy() #Snapshot 2 teste.

#UPDATE
update_ids = snapshot_2.sample( #Escolhe aleatoriamente 20 clientes para dar update.
    20
).index

snapshot_2.loc[ #Atualizar o Distrito.
    update_ids,
    "district"
] = "Lisboa"

snapshot_2.loc[ #Atualiza o Risco.
    update_ids,
    "risk_segment"
] = "Alto"

#DELETES

delete_ids = snapshot_2.sample(
    10
).index

snapshot_2 = snapshot_2.drop(
    delete_ids
)

#INSERTS

new_customers = pd.DataFrame([
{
    "customer_id":"C900001",
    "name":"Cliente CDC 1",
    "birth_date":"1990-01-01",
    "district":"Porto",
    "risk_segment":"Baixo",
    "registration_date":"2025-01-01"
},
{
    "customer_id":"C900002",
    "name":"Cliente CDC 2",
    "birth_date":"1985-03-10",
    "district":"Braga",
    "risk_segment":"Médio",
    "registration_date":"2025-01-02"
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