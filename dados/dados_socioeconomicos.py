import requests
import pandas as pd
import sqlite3
import json
from datetime import datetime
from io import BytesIO
import re

NUTS_MAP = {
    '11': 'Norte', 
    '15': 'Algarve', 
    '19': 'Centro', 
    '1A': 'Grande Lisboa',
    '1B': 'Península de Setúbal',
    '1C': 'Alentejo',
    '1D': 'Oeste e Vale do Tejo',
    '20': 'Região Autónoma dos Açores',
    '30': 'Região Autónoma da Madeira',
    'PT': 'Total Nacional'
}

# 1 -> indica o periodo mais recente
periodo_de_dados = 1

def normalizar_periodo(periodo_str):
    """
    Converte "1º trimestre de 2025" em (2025, 1) para ordenação.
    """
    try:
        # Extrair números da string usando Expressões Regulares
        numeros = re.findall(r'\d+', periodo_str)
        if len(numeros) >= 2:
            trimestre = int(numeros[0])
            ano = int(numeros[1])
            return ano, trimestre
    except:
        pass
    return None, None

def get_taxa_desemprego():
    '''
    Retorna a taxa de desemprego por região
    Região pode ser : Norte, Centro, Lisboa, etc.
    '''
    print("######################### Taxa de Desemprego por Região #########################")

    url = (
        f"https://www.ine.pt/ine/json_indicador/pindica.jsp?"
        f"op=2&varcd=0012136&Dim1=T&lang=PT"
    )

    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        if not data or 'Dados' not in data[0]:
            return "Estrutura JSON inválida ou vazia. Não foi possível encontrar a chave 'Dados'."

        dados_por_trimeste = data[0].get("Dados", [])

        if not dados_por_trimeste:
            return "Nenhum dado disponível"


        periodo_mais_recente = list(dados_por_trimeste.keys())[-periodo_de_dados]
        dados = dados_por_trimeste[periodo_mais_recente]

        registos_finais = []
        for item in dados:
            nuts_code = item.get("geocod")
            sexo_code = item.get("dim_3_t")
            if nuts_code in NUTS_MAP and sexo_code in ['H', 'M', 'HM']:
                registos_finais.append({
                    'nuts_code': nuts_code,
                    'nuts_name': item.get("geodsg"),
                    'sexo': sexo_code,
                    'taxa': item.get("valor"),
                    'trimestre': periodo_mais_recente
                })

        df = pd.DataFrame(registos_finais)

        df.loc[:, 'taxa'] = pd.to_numeric(df['taxa'], errors='coerce').astype(float)

        df_pivot = df.pivot(
            index=['nuts_code', 'nuts_name', 'trimestre'],
            columns='sexo',
            values='taxa'
        ).reset_index()

        df_pivot.rename(columns={
            'HM': 'taxa_HM',
            'H': 'taxa_Homem',
            'M': 'taxa_Mulher',
            'nuts_name': 'regiao'
        }, inplace=True)

        df_final = df_pivot[['nuts_code', 'regiao', 'taxa_HM', 'taxa_Homem', 'taxa_Mulher', 'trimestre']]

        df_filtered = df_final.copy()

        conn = sqlite3.connect('dados_socioeconomicos.db')
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS taxa_desemprego (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nuts_code TEXT NOT NULL,
                regiao TEXT NOT NULL,
                taxa_HM REAL,
                taxa_Homem REAL,
                taxa_Mulher REAL,
                trimestre INTEGER,
                ano INTEGER
            );
        ''')

        novos_registos = 0
        for _, row in df_filtered.iterrows():
            periodo_raw = str(row['trimestre'])
            ano, trimestre = normalizar_periodo(periodo_raw)

            #verificar se os dados já existem na base de dados
            query_check = """
                SELECT 1 FROM taxa_desemprego
                WHERE regiao = ? AND ano = ? AND trimestre = ?
            """
            cursor.execute(query_check, (row['regiao'], ano, trimestre))

            if not cursor.fetchone():
                novos_registos += 1

                cursor.execute("""
                    INSERT INTO taxa_desemprego (
                        nuts_code, regiao, taxa_HM, taxa_Homem, taxa_Mulher, trimestre, ano
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, (
                    row["nuts_code"],
                    row["regiao"],
                    row["taxa_HM"],
                    row["taxa_Homem"],
                    row["taxa_Mulher"],
                    trimestre,
                    ano
                ))

        if novos_registos > 0:
            print(f"Novos registos inseridos: {novos_registos}")
            print("Dados guardados na base de dados 'dados_socioeconomicos.db' na tabela 'taxa_desemprego'.")
        else:
            print("Nenhum novo registo para inserir.")
    
        conn.commit()
        conn.close()

    except Exception as e:
        print(f"Erro ao obter dados: {e}")
        return None
    
def get_rendimento_medio_regional():
    '''
    Retorna o rendimento médio por região
    Região pode ser : Norte, Centro, Lisboa, etc.
    '''
    print("######################### Rendimento Médio por Região #########################")
    url = (
        f"https://www.ine.pt/ine/json_indicador/pindica.jsp?"
        f"op=2&varcd=0012134&Dim1=T&lang=PT"
    )

    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        if not data or 'Dados' not in data[0]:
            return "Estrutura JSON inválida ou vazia. Não foi possível encontrar a chave 'Dados'."

        dados_por_trimestre = data[0].get("Dados", [])
        if not dados_por_trimestre:
            return "Nenhum dado disponível"
        
        periodo_mais_recente = list(dados_por_trimestre.keys())[-periodo_de_dados]
        dados = dados_por_trimestre[periodo_mais_recente]

        registos_finais = []
        for item in dados:
            nuts_code = item.get("geocod")
            if nuts_code in NUTS_MAP:
                registos_finais.append({
                    'nuts_code': nuts_code,
                    'nuts_name': item.get("geodsg"),
                    'area': item.get("dim_3_t"),
                    'rendimento_medio': item.get("valor"),
                    'trimestre': periodo_mais_recente
                })

        df = pd.DataFrame(registos_finais)

        df.loc[:, 'rendimento_medio'] = pd.to_numeric(df['rendimento_medio'], errors='coerce').astype(float)

        df_pivot = df.pivot(
            index=['nuts_code', 'nuts_name', 'trimestre'],
            columns='area',
            values='rendimento_medio'
        ).reset_index()

        df_pivot.rename(columns={
            'nuts_name': 'regiao',
            'Agricultura, produção animal, caça, floresta e pesca': 'setor_1',
            'Indústria, construção, energia e água': 'setor_2',
            'Serviços': 'setor_3',
            'Total': 'total'
        }, inplace=True)

        df_pivot = df_pivot[['nuts_code', 'regiao', 'setor_1', 'setor_2', 'setor_3', 'total', 'trimestre']]

        conn = sqlite3.connect('dados_socioeconomicos.db')
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rendimento_medio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nuts_code TEXT NOT NULL,
                regiao TEXT NOT NULL,
                setor_1 REAL,
                setor_2 REAL,
                setor_3 REAL,
                total REAL,
                trimestre INTEGER,
                ano INTEGER
            );
        ''')

        novos_registos = 0
        for _, row in df_pivot.iterrows():
            periodo_raw = str(row['trimestre'])
            ano, trimestre = normalizar_periodo(periodo_raw)

            #verificar se os dados já existem na base de dados
            query_check = """
                SELECT 1 FROM rendimento_medio
                WHERE regiao = ? AND ano = ? AND trimestre = ?
            """

            cursor.execute(query_check, (row['regiao'], ano, trimestre))

            if not cursor.fetchone():
                novos_registos += 1
                cursor.execute("""
                    INSERT INTO rendimento_medio (
                        nuts_code, regiao, setor_1, setor_2, setor_3, total, trimestre, ano
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    row["nuts_code"],
                    row["regiao"],
                    row["setor_1"],
                    row["setor_2"],
                    row["setor_3"],
                    row["total"],
                    trimestre,
                    ano
                ))
        
        if novos_registos > 0:
            print(f"Novos registos inseridos: {novos_registos}")
            print("Dados guardados na base de dados 'dados_socioeconomicos.db' na tabela 'rendimento_medio'.")
        else:
            print("Nenhum novo registo para inserir.")
    
        conn.commit()
        conn.close()  

    except Exception as e:
        print(f"Erro ao obter dados: {e}")
        return None 

def get_nivel_escolaridade(): 
    
    '''
    Retorna o nível de escolaridade por região
    Região pode ser : Norte, Centro, Lisboa, etc.
    '''
    print("######################### Nível de Escolaridade por Região #########################")
    url = (
        f"https://www.ine.pt/ine/json_indicador/pindica.jsp?"
        f"op=2&varcd=0012132&Dim1=T&lang=PT"
    )

    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        if not data or 'Dados' not in data[0]:
            return "Estrutura JSON inválida ou vazia. Não foi possível encontrar a chave 'Dados'."
        
        dados_por_trimestre = data[0].get("Dados", [])
        if not dados_por_trimestre:
            return "Nenhum dado disponível"
        
        periodo_mais_recente = list(dados_por_trimestre.keys())[-periodo_de_dados]
        dados = dados_por_trimestre[periodo_mais_recente]

        registos_finais = []
        for item in dados:
            nuts_code = item.get("geocod")
            sexo_code = item.get("dim_3_t")
            idade_range = item.get("dim_4")
            if nuts_code in NUTS_MAP and sexo_code == 'HM' and idade_range == 'T':
                registos_finais.append({
                    'nuts_code': nuts_code,
                    'nuts_name': item.get("geodsg"),
                    'nivel_escolaridade': item.get("dim_5_t"),
                    'valor': item.get("valor"),
                    'trimestre': periodo_mais_recente
                })

        df = pd.DataFrame(registos_finais)
        df.loc[:, 'valor'] = pd.to_numeric(df['valor'], errors='coerce').astype(float)

        df_pivot = df.pivot(
            index=['nuts_code', 'nuts_name', 'trimestre'],
            columns='nivel_escolaridade',
            values='valor'
        ).reset_index()

        df_pivot.rename(columns={
            'nuts_name': 'regiao',
            'Básico - 1º Ciclo': 'Básico_1_Ciclo',
            'Básico - 2º Ciclo': 'Básico_2_Ciclo',
            'Básico - 3º Ciclo': 'Básico_3_Ciclo',
            'Secundário e pós-secundário': 'Secundário',
        }, inplace=True)

        df_final = df_pivot[['nuts_code', 'regiao', 'Nenhum', 'Básico_1_Ciclo', 'Básico_2_Ciclo', 'Básico_3_Ciclo', 'Secundário', 'Superior', 'trimestre']]
        conn = sqlite3.connect('dados_socioeconomicos.db')
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nivel_escolaridade (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nuts_code TEXT NOT NULL,
                regiao TEXT NOT NULL,
                NE_Nenhum REAL,
                NE_Básico_1_Ciclo REAL,
                NE_Básico_2_Ciclo REAL,
                NE_Básico_3_Ciclo REAL,
                NE_Secundário REAL,
                NE_Superior REAL,
                trimestre INTEGER,
                ano INTEGER
            );
        ''')

        novos_registos = 0
        for _, row in df_final.iterrows():
            periodo_raw = str(row['trimestre'])
            ano, trimestre = normalizar_periodo(periodo_raw)

            #verificar se os dados já existem na base de dados
            query_check = """
                SELECT 1 FROM nivel_escolaridade
                WHERE regiao = ? AND ano = ? AND trimestre = ?
            """
            cursor.execute(query_check, (row['regiao'], ano, trimestre))

            if not cursor.fetchone():

                cursor.execute("""
                    INSERT INTO nivel_escolaridade (
                        nuts_code, regiao, NE_Nenhum, NE_Básico_1_Ciclo, NE_Básico_2_Ciclo,
                        NE_Básico_3_Ciclo, NE_Secundário, NE_Superior, trimestre, ano
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    row["nuts_code"],
                    row["regiao"],
                    row["Nenhum"],
                    row["Básico_1_Ciclo"],
                    row["Básico_2_Ciclo"],
                    row["Básico_3_Ciclo"],
                    row["Secundário"],
                    row["Superior"],
                    trimestre,
                    ano,
                ))
                novos_registos += 1
        
        if novos_registos > 0:
            print(f"Novos registos inseridos: {novos_registos}")
            print("Dados guardados na base de dados 'dados_socioeconomicos.db' na tabela 'nivel_escolaridade'.")
        else:
            print("Nenhum novo registo para inserir.")
    

        conn.commit()
        conn.close()
                            
    except Exception as e:
        print(f"Erro ao obter dados: {e}")
        return None
    
# valoe medio das rendas por m2 em euros
def get_valor_rendas():
    """
    Retorna o valor médio das rendas por m2 em euros.
    Região pode ser : Norte, Centro, Lisboa, etc.
    """
    print("######################### Valor Médio das Rendas por m2 #########################")

    url = (
        f"https://www.ine.pt/ine/json_indicador/pindica.jsp?"
        f"op=2&varcd=0012571&Dim1=T&lang=PT"
    )

    try:
        response = requests.get(url)
        data = response.json()

        if not data or 'Dados' not in data[0]:
            return "Estrutura JSON inválida ou vazia. Não foi possível encontrar a chave 'Dados'."

        dados_por_trimestre = data[0].get("Dados", [])
        if not dados_por_trimestre:
            return "Nenhum dado disponível"

        periodo_mais_recente = list(dados_por_trimestre.keys())[-periodo_de_dados]
        dados = dados_por_trimestre[periodo_mais_recente]

        registos_finais = []
        for item in dados:
            nuts_code = item.get("geocod")
            if nuts_code in NUTS_MAP:
                registos_finais.append({
                    'nuts_code': nuts_code,
                    'regiao': item.get("geodsg"),
                    'valor': item.get("valor"),
                    "periodo": periodo_mais_recente
                })
        
        df = pd.DataFrame(registos_finais)
        df.loc[:, 'valor'] = pd.to_numeric(df['valor'], errors='coerce').astype(float)

        conn = sqlite3.connect('dados_socioeconomicos.db')
        cursor = conn.cursor()

        #criar tabela
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS valor_rendas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nuts_code TEXT NOT NULL,
                regiao TEXT NOT NULL,
                valor REAL,
                trimestre INTEGER,
                ano INTEGER
            );
        """)

        novos_registos = 0
        for _, row in df.iterrows():
            periodo_raw = str(row['periodo'])
            ano, trimestre = normalizar_periodo(periodo_raw)
        
            #verificar se os dados já existem na base de dados
            query_check = """
                SELECT 1 FROM valor_rendas
                WHERE regiao = ? AND ano = ? AND trimestre = ?
            """
            cursor.execute(query_check, (row['regiao'], ano, trimestre))

            if not cursor.fetchone():
                query_insert = """
                    INSERT INTO valor_rendas (nuts_code, regiao, valor, ano, trimestre)
                    VALUES (?, ?, ?, ?, ?)
                """
                
                cursor.execute(query_insert, (
                    row['nuts_code'],
                    row['regiao'],
                    row['valor'],
                    ano,
                    trimestre
                ))
                novos_registos += 1

        if novos_registos > 0:
            print(f"Novos registos inseridos: {novos_registos}")
            print("Dados guardados na base de dados 'dados_socioeconomicos.db' na tabela 'valor_rendas'.")
        else:
            print("Nenhum novo registo para inserir.")

        conn.commit()
        conn.close()
        
    
    except Exception as e:
        return f"Erro ao obter dados: {e}"

if __name__ == "__main__":
        get_taxa_desemprego()
        get_rendimento_medio_regional()
        get_nivel_escolaridade()
        get_valor_rendas()