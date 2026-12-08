import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)
import random #Importa a biblioteca random, que permite escolher valores aleatórios (por exemplo, distrito ou segmento de risco)
from faker import Faker #Importa a biblioteca Faker, que permite gerar dados fictícios mas realistas (nomes, datas, moradas)

fake = Faker("pt_PT") #Configura o gerador Faker para Portugal, de modo a que os dados gerados sejam portugueses.

customers = pd.read_csv(
    "data/source/customers.csv"
)

accounts = pd.read_csv( #Lê o ficheiro accounts.csv que já criámos a partir do generate_accounts.py.
    "data/source/accounts.csv"
)

transactions = [] #Cria lista vazia onde vai guardar todas as transações que irão ser criadas.


for i in range(100000): #Cria 100000 transações.

    account = accounts.sample(1).iloc[0] #Escolhe uma conta aleatória.
    customer_id = account["customer_id"]

    customer = customers[
        customers["customer_id"]
        == customer_id
    ].iloc[0]

    risk = customer["risk_segment"]

    if risk == "Baixo":

        transaction_type = random.choices(
            ["Depósito",
             "Transferência",
             "Levantamento"],
            weights=[60,25,15],
            k=1
        )[0]

        amount = round(
            random.uniform(
                500,
                10000
            ),
            2
        )

    elif risk == "Médio":

        transaction_type = random.choices(
            ["Depósito",
             "Transferência",
             "Levantamento"],
            weights=[40,40,20],
            k=1
        )[0]

        amount = round(
            random.uniform(
                100,
                5000
            ),
            2
        )

    else:

        transaction_type = random.choices(
            ["Depósito",
             "Transferência",
             "Levantamento"],
            weights=[20,60,20],
            k=1
        )[0]

        amount = round(
            random.uniform(
                10,
                1500
            ),
            2
        )
    opening_date = pd.to_datetime( #Vai buscar a data de abertura da conta.
    account["opening_date"]
    )
    transaction_date = fake.date_between( #Gera uma data aleatória de transação depois da data de abertura de conta.
    start_date=opening_date.date(),
    end_date="today"
)
    transaction = { #Cria dicionário Python.

        "transaction_id": f"T{i+1:06}", #Cria identificador único da transação. :06 significa utilizar sempre 6 dígitos.

        "account_id": account["account_id"], #Associa a transação à conta aleatória escolhida. 

        "transaction_type": transaction_type, 

        "amount": amount,

        "transaction_date": transaction_date

    }

    transactions.append(transaction) #Guarda a transação criada na lista.

df = pd.DataFrame(transactions) #Converte a lista de transações para uma tabela Pandas.

df.to_csv(
    "data/source/transactions.csv", #Guarda a tabela num ficheiro CSV sem a coluna adicional de indíce.
    index=False
)

print("Transações geradas!") #Mensagem no terminal para confirmar que o script terminou com sucesso.