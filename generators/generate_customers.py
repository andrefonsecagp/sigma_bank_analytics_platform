from faker import Faker #Importa a biblioteca Faker, que permite gerar dados fictícios mas realistas (nomes, datas, moradas)
import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)
import random #Importa a biblioteca random, que permite escolher valores aleatórios (por exemplo, distrito ou segmento de risco)

fake = Faker("pt_PT") #Configura o gerador Faker para Portugal, de modo a que os nomes gerados sejam portugueses.

districts = [
    "Lisboa",
    "Beja",
    "Porto",
    "Braga",
    "Bragança",
    "Coimbra",
    "Aveiro",
    "Faro",
    "Leiria",
    "Setúbal",
    "Castelo Branco",
    "Viseu",
    "Évora",
    "Guarda",
    "Portalegre",
    "Santarém",
    "Viana do Castelo",
    "Vila Real"
] #Lista dos possíveis distritos dos clientes. Depois será escolhido aleatoriamente um deles para cada cliente.

risk_segments = [
    "Baixo",
    "Médio",
    "Alto"
] #Define os segmentos de risco existentes no banco.

customers = [] #Cria lista vazia para que todos os clientes gerados sejam guardados aqui antes de serem exportados.

for i in range(5000): #Ciclo para gerar clientes. Vai executar o código dentro do ciclo 5000x.

    customer = { #Cria um dicionário Python. Cada dicionário vai representar um cliente.

        "customer_id": f"C{i+1:06}", #Cria identificador único para o cliente. :06 significa utilizar sempre 6 dígitos.

        "name": fake.name(), #Gera um nome português aleatório.

        "birth_date": fake.date_of_birth( #Gera uma data de nascimento. A idade do cliente ficará entre os valores atribuídos a minimum_age e maximum_age.
            minimum_age=18,
            maximum_age=100
        ),

        "district": random.choice(districts), #Escolhe aleatoriamente um distrito da lista.

        "risk_segment": random.choices( #Escolhe aleatoriamente o segmento de risco para atribuir ao cliente com base em %usualmente verificadas em bancos reais.
            risk_segments,
            weights=[60,30,10],
            k=1
        )[0],

        "registration_date": fake.date_between( #Gera uma data de registo no banco, com intervalo nos últimos 5 anos.
            start_date="-5y",
            end_date="today"
        )

    }

    customers.append(customer) #Guardar o cliente na lista.

df = pd.DataFrame(customers) #Converte a lista de clientes para uma tabela Pandas.

df.to_csv( #Guarda a tabela num ficheiro CSV.
    "data/source/customers.csv",
    index=False
)

print("Clientes gerados!") #Mensagem no terminal para confirmar que o script terminou com sucesso.
