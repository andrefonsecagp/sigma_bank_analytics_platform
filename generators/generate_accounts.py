import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)
import random #Importa a biblioteca random, que permite escolher valores aleatórios (por exemplo, distrito ou segmento de risco)
from faker import Faker #Importa a biblioteca Faker, que permite gerar dados fictícios mas realistas (nomes, datas, moradas)

fake = Faker("pt_PT") #Configura o gerador Faker para Portugal, de modo a que os dados gerados sejam portugueses.

customers = pd.read_csv( #Lê o ficheiro customers.csv que já criámos a partir do generate_customers.py.
    "data/source/customers.csv"
)

agencies = pd.read_csv( #Lê o ficheiro agencies.csv que já criámos a partir do generate_agencies.py.
    "data/source/agencies.csv"
)

accounts = [] #Cria lista vazia onde vai guardar todas as contas que irão ser criadas.

for i in range(10000): #Cria 10000 contas.

    random_customer = customers.sample(1).iloc[0] #Escolhe uma linha (ou seja, um cliente) aleatória da tabela Customers.

    random_agency = agencies.sample(1).iloc[0] #Escolhe uma linha (ou seja, uma agência) aleatória da tabela Agencies.
    registration_date = pd.to_datetime( #Lê data de registo do cliente.
            random_customer["registration_date"]
    )
    opening_date = fake.date_between( #Cria data de abertura de conta depois da data de registo do cliente.
                start_date=registration_date.date(),
                end_date="today"
            )
    account = { #Cria um registo, ou seja, uma conta.

        "account_id": f"A{i+1:06}", #Cria identificador único da conta. :06 significa utilizar sempre 6 dígitos.

        "customer_id": random_customer["customer_id"], #Liga a conta a um cliente.

        "agency_id": random_agency["agency_id"], #Liga a conta a uma agência.

        "account_type": random.choice([ #Escolhe aleatoriamente o tipo de conta entre Corrente e Poupança.
            "Corrente",
            "Poupança"
        ]),
        "opening_date" : opening_date

    }

    accounts.append(account) #Guarda a conta criada na lista.

df = pd.DataFrame(accounts) #Converte a lista de contas para uma tabela Pandas.

df.to_csv( #Guarda a tabela num ficheiro CSV.
    "data/source/accounts.csv",
    index=False
)

print("Contas geradas!") #Mensagem no terminal para confirmar que o script terminou com sucesso.