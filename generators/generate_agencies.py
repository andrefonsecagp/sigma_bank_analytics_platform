import pandas as pd #Importa a biblioteca Pandas e dá-lhe o nome abreviado de pd (esta biblioteca vai ser utilizada para criar tabelas e exportar dados para ficheiros CSV)

agencies = [ #Cria uma lista chamada agencies. A lista vai guardar todas as agências do banco.

    { #Inicia o dicionário Python.
        "agency_id": 1, #Identificador único da agência.
        "agency_name": "Lisboa Centro", #Nome da agência.
        "district": "Lisboa", #Distrito onde a agência está localizada.
        "region": "Sul", #Região do País.
        "opening_date": "2010-01-15" #Data de Abertura da Agência.
    }, #Fecha a primeira agência e passa para a seguinte.

    {
        "agency_id": 2,
        "agency_name": "Porto Centro",
        "district": "Porto",
        "region": "Norte",
        "opening_date": "2012-03-10"
    },

    {
        "agency_id": 3,
        "agency_name": "Braga Norte",
        "district": "Braga",
        "region": "Norte",
        "opening_date": "2015-06-20"
    },

    {
        "agency_id": 4,
        "agency_name": "Coimbra Centro",
        "district": "Coimbra",
        "region": "Centro",
        "opening_date": "2014-04-12"
    },

    {
        "agency_id": 5,
        "agency_name": "Faro Sul",
        "district": "Faro",
        "region": "Sul",
        "opening_date": "2018-09-01"
    },
    
    {
        "agency_id": 6,
        "agency_name": "Aveiro Comercial",
        "district": "Aveiro",
        "region": "Centro",
        "opening_date": "2016-02-18"
    },

    {
        "agency_id": 7,
        "agency_name": "Leiria Centro",
        "district": "Leiria",
        "region": "Centro",
        "opening_date": "2013-07-25"
    },

    {
        "agency_id": 8,
        "agency_name": "Setúbal Sul",
        "district": "Setúbal",
        "region": "Sul",
        "opening_date": "2011-11-10"
    },

    {
        "agency_id": 9,
        "agency_name": "Viseu Interior",
        "district": "Viseu",
        "region": "Centro",
        "opening_date": "2017-01-30"
    },

    {
        "agency_id": 10,
        "agency_name": "Guarda Serra",
        "district": "Guarda",
        "region": "Centro",
        "opening_date": "2019-04-14"
    },

    {
        "agency_id": 11,
        "agency_name": "Évora Alentejo",
        "district": "Évora",
        "region": "Sul",
        "opening_date": "2015-09-03"
    },

    {
        "agency_id": 12,
        "agency_name": "Castelo Branco Centro",
        "district": "Castelo Branco",
        "region": "Centro",
        "opening_date": "2016-12-21"
    },

    {
        "agency_id": 13,
        "agency_name": "Viana Atlântico",
        "district": "Viana do Castelo",
        "region": "Norte",
        "opening_date": "2014-06-10"
    },

    {
        "agency_id": 14,
        "agency_name": "Vila Real Douro",
        "district": "Vila Real",
        "region": "Norte",
        "opening_date": "2018-08-01"
    },

    {
        "agency_id": 15,
        "agency_name": "Bragança Nordeste",
        "district": "Bragança",
        "region": "Norte",
        "opening_date": "2020-02-20"
    }

]

df = pd.DataFrame(agencies) #Converte a lista de agências para uma tabela Pandas.

df.to_csv( #Começa a exportação do DataFrame.
    "data/source/agencies.csv", #Define onde o ficheiro será guardado.
    index=False #Impede o Pandas de criar uma coluna extra.
)

print("Agências geradas!") #Mensagem no terminal para confirmar que o script terminou com sucesso.