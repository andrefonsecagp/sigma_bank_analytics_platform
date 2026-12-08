import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)
import random #Importa a biblioteca random, que permite escolher valores aleatórios (por exemplo, distrito ou segmento de risco)
from faker import Faker #Importa a biblioteca Faker, que permite gerar dados fictícios mas realistas (nomes, datas, moradas)

fake = Faker("pt_PT") #Configura o gerador Faker para Portugal, de modo a que os dados gerados sejam portugueses.

customers = pd.read_csv( #Lê o ficheiro customers.csv que já criámos a partir do generate_customers.py.
    "data/source/customers.csv"
)

loans = [] #Cria lista vazia onde vai guardar todos os créditos que irão ser criados.

loan_products = [ #Define os tipos de créditos.
    "Habitação",
    "Automóvel",
    "Pessoal"
]

for i in range(3000): #Cria 3000 créditos.

    random_customer = customers.sample(1).iloc[0] #Escolhe uma linha (ou seja, um cliente) aleatória da tabela Customers.
    registration_date = pd.to_datetime( #Lê a data de registo do cliente.
    random_customer["registration_date"]
    )
    loan_date = fake.date_between( #Cria data de contratação de empréstimo depois da data de registo do cliente.
            start_date=registration_date.date(),
            end_date="today"
        )
    loan_term_months = random.choice(
    [12,24,36,48,60]
    )

    loan = {

        "loan_id": f"L{i+1:06}", #Cria identificador único do crédito. :06 significa utilizar sempre 6 dígitos.

        "customer_id": random_customer["customer_id"], #Liga o crédito a um cliente.

        "loan_product": random.choice( #Escolhe um produto de crédito aleatório.
            loan_products
        ),

        "loan_amount": random.randint( #Gera um valor aleatório que irá representar o valor financiado.
            1000,
            500000
        ),

        "interest_rate": round(
            random.uniform(2, 8), #Gera um número decimal que será a taxa de juro e arredonda para duas casas decimais.
            2
        ),

        "loan_date" : loan_date,

        "loan_term_months": loan_term_months
    }

    loans.append(loan) #Guarda o crédito criado na lista.

df = pd.DataFrame(loans) #Converte a lista de créditos para uma tabela Pandas.

df.to_csv( #Guarda a tabela num ficheiro CSV.
    "data/source/loans.csv",
    index=False
)

print("Créditos gerados!") #Mensagem no terminal para confirmar que o script terminou com sucesso.