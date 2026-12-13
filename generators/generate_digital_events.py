import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)
import random #Importa a biblioteca random, que permite escolher valores aleatórios (por exemplo, distrito ou segmento de risco)
from faker import Faker #Importa a biblioteca Faker, que permite gerar dados fictícios mas realistas (nomes, datas, moradas)

fake = Faker("pt_PT") #Configura o gerador Faker para Portugal, de modo a que os dados gerados sejam portugueses.

customers = pd.read_csv( #Lê o ficheiro customers.csv que já criámos a partir do generate_customers.py.
    "data/source/customers.csv"
)

events = [] #Cria lista vazia onde vai guardar todos os eventos digitais que serão criados.

channels = [ #Cria lista com os tipos possíveis de canais digitais.
    "Web",
    "Mobile"
]

event_types = [ #Cria lista com as operações digitais possíveis.
    "Login",
    "Pagamento Online",
    "Transferência Online"
]

for _, customer in customers.iterrows():

    customer = customers.sample(1).iloc[0] #Escolhe um cliente aleatório.
    
    birth_date = pd.to_datetime(
    customer["birth_date"]
    )

    age = (
        pd.Timestamp.now().year
        -
        birth_date.year
    )

    registration_date = pd.to_datetime( #Vai verificar a data de registo do cliente.
        customer["registration_date"]
    )

    event_timestamp = fake.date_time_between( #Gera uma data de evento digital que seja posterior à data de registo do cliente.
        start_date=registration_date,
        end_date="now"
    )

    if age < 30:

        channel = random.choices(
            ["Mobile", "Web"],
            weights=[80,20],
            k=1
        )[0]

    elif age < 50:

        channel = random.choices(
            ["Mobile", "Web"],
            weights=[60,40],
            k=1
        )[0]

    else:

        channel = random.choices(
            ["Mobile", "Web"],
            weights=[30,70],
            k=1
        )[0]


    if age < 30:

        num_events = random.randint(
            50,
            80
        )

    elif age < 50:

        num_events = random.randint(
            30,
            50
        )

    else:

        num_events = random.randint(
            10,
            25
        )
    
    event_counter = 1
    for _ in range(num_events):
        event = { #Cria dicionário Python.

            "event_id": f"E{event_counter:06}", #Cria identificador único do evento digital. :06 significa utilizar sempre 6 dígitos.

            "customer_id": customer["customer_id"], #Associa o evento digital ao cliente escolhido aleatoriamente. 

            "channel": channel,

            "event_type": random.choice( #Escolhe aleatoriamente um dos eventos digitais possíveis.
                event_types
            ),

            "event_timestamp": event_timestamp

        }
        event_counter += 1

        events.append(event) #Guarda o evento criado na lista.

df = pd.DataFrame(events) #Converte a lista de eventos digitais para uma tabela Pandas.

df.to_csv( #Guarda a tabela num ficheiro CSV sem a coluna adicional de indíce.
    "data/source/digital_events.csv", 
    index=False
)

print("Eventos digitais gerados!") #Mensagem no terminal para confirmar que o script terminou com sucesso.
