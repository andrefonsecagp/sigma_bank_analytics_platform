import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)
import random #Importa a biblioteca random, que permite escolher valores aleatórios (por exemplo, distrito ou segmento de risco)
from faker import Faker #Importa a biblioteca Faker, que permite gerar dados fictícios mas realistas (nomes, datas, moradas)

fake = Faker("pt_PT") #Configura o gerador Faker para Portugal, de modo a que os dados gerados sejam portugueses.

loans = pd.read_csv( #Lê o ficheiro loans.csv que já criámos a partir do generate_loans.py.
    "data/source/loans.csv"
)

payments = [] #Cria lista vazia onde vai guardar todos os pagamentos que irão ser criados.

payment_counter = 1 #Vai permitir criar os IDs únicos.

for _, loan in loans.iterrows(): #iterrows() percorre todas as linhas da tabela. Cada vez que passa no ciclo loan representa um empréstimo diferente.

    number_payments = 10 #Define nº pagamentos do empréstimo.
    loan_date = pd.to_datetime( #Vai buscar a data da contratação do empréstimo.
    loan["loan_date"]
    )
    payment_date = fake.date_between( #Cria data de pagamento depois da data da contratação do empréstimo.
                start_date=loan_date.date(),
                end_date="today"
            ),
    capital_paid = round(
    random.uniform(200, 2000),
    2
    )

    interest_paid = round(
    capital_paid *
    random.uniform(0.02, 0.15),
    2
    )
    for _ in range(number_payments): #Repete o processo tantas vezes quanto o número de prestações.

        payment = { #Cria um dicionário. Cada dicionário representa uma prestação.

            "payment_id": f"P{payment_counter:06}", #Cria identificador único do pagamento. :06 significa utilizar sempre 6 dígitos.

            "loan_id": loan["loan_id"], #Associa o pagamento a um crédito.

        
            "capital_paid" : capital_paid,
            "interest_paid" : interest_paid,
            "payment_date" : payment_date
        }

        payments.append(payment) #Guarda o pagamento criado na lista.

        payment_counter += 1 #Serve para que o próximo pagamento tenha outro ID.

df = pd.DataFrame(payments) #Converte a lista de pagamentos para uma tabela Pandas.

df.to_csv(
    "data/source/loan_payments.csv", #Guarda a tabela num ficheiro CSV sem a coluna adicional de indíce.
    index=False
)

print("Pagamentos de crédito gerados!") #Mensagem no terminal para confirmar que o script terminou com sucesso.