from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

import re
import time

import requests
from bs4 import BeautifulSoup

import pandas as pd
from io import BytesIO

import sqlite3

from datetime import datetime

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

DB_NAME = 'contexto_laboral.db'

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

def combine_institution_name(row):
    """
    Combina Estabelecimento e Unidade Organica numa só string.
    Se forem iguais ou a Unidade Organica for nula, devolve apenas o Estabelecimento.
    """
    inst = row.get('Estabelecimento')
    unit = row.get('UnidadeOrganica')
    
    if pd.isna(inst) or not inst:
        return unit if unit else None
        
    # Limpar espaços e converter para minúsculas para comparação robusta
    inst_clean = inst.strip().lower()
    unit_clean = unit.strip().lower() if pd.notna(unit) and unit else None
    
    # Se a Unidade Organica for nula, vazia, ou igual ao Estabelecimento
    if not unit_clean or inst_clean == unit_clean:
        return inst
    else:
        # Se forem diferentes
        return f"{inst} - {unit}"

def get_desemprego_por_curso():
    print("######################### Desemprego por Curso #########################")

    page_url = "https://infocursos.medu.pt/bds.asp"
    base_url = "https://infocursos.medu.pt/"

    # Configurações do Chrome headless sem interface gráfica
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    # Inicializar o driver
    print("A carregar a página...")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    # Aceder à página
    driver.get(page_url)
    time.sleep(5)  # esperar 5 segundos para garantir que o javascript é executado

    # Extrair HTML renderizado
    soup = BeautifulSoup(driver.page_source, 'html.parser')
    driver.quit()
    print("Página carregada e HTML extraído.")

    full_url = ""

    # Procurar links para ficheiros XLS mais recente
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.endswith('.xlsx'):
            full_url = base_url + href
            break

    print(f"Ficheiro Excel encontrado: {full_url}")

    response = requests.get(full_url)
    response.raise_for_status()

    # Ler Excel
    df = pd.read_excel(BytesIO(response.content), sheet_name="Desemprego Registado", skiprows=4,header=0)

    coluna_desempregados = [c for c in df.columns if "NumeroDiplomadosDesempregados" in c][0]

    #Extrair ano
    ano_match = re.search(r'\d{4}', coluna_desempregados)
    ano_dados = int(ano_match.group()) if ano_match else 0


    colunas_desejadas = [
        "Estabelecimento",
        "UnidadeOrganica",
        "NomeCurso",
        "NumeroDiplomadosCurso",
        coluna_desempregados,
        "TaxaDesempregoRegistadoCurso"
    ]

    df_filtered = df[colunas_desejadas].copy()

    df_filtered.loc[:, 'nome_instituicao'] = df_filtered.apply(combine_institution_name, axis=1)

    df_filtered.dropna(
        subset=["Estabelecimento", "NomeCurso"], 
        inplace=True
    )

    novas_colunas = {
        "NomeCurso": "nome_curso",
        "NumeroDiplomadosCurso": "num_diplomados",
        coluna_desempregados: "num_diplomados_desempregados",
        "TaxaDesempregoRegistadoCurso": "taxa_desemprego_registado_curso"
    }
    df_filtered.rename(columns=novas_colunas, inplace=True)

    # Conversão de Tipos
    df_filtered['num_diplomados'] = pd.to_numeric(df_filtered['num_diplomados'], errors='coerce').fillna(0).astype(int)
    df_filtered['num_diplomados_desempregados'] = pd.to_numeric(df_filtered['num_diplomados_desempregados'], errors='coerce').fillna(0).astype(int)
    df_filtered['taxa_desemprego_registado_curso'] = pd.to_numeric(df_filtered['taxa_desemprego_registado_curso'], errors='coerce').fillna(0).astype(float)


    conn = sqlite3.connect('contexto_laboral.db')
    cursor = conn.cursor()

    # Criar a tabela
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS desemprego_por_curso (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT,
            nome_curso TEXT,
            num_diplomados INTEGER,
            num_diplomados_desempregados INTEGER,
            taxa_desemprego_registado_curso REAL,
            ano INTEGER
        );
    """)

    novos = 0
    # Inserir os dados
    for _, row in df_filtered.iterrows():
        check = "SELECT 1 FROM desemprego_por_curso WHERE nome_instituicao = ? AND nome_curso = ? AND ano = ?"
        cursor.execute(check, (row['nome_instituicao'], row['nome_curso'], ano_dados))

        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO desemprego_por_curso (
                    nome_instituicao, nome_curso, num_diplomados,
                    num_diplomados_desempregados, taxa_desemprego_registado_curso, ano
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                row['nome_instituicao'],
                row['nome_curso'],
                row['num_diplomados'],
                row['num_diplomados_desempregados'],
                row['taxa_desemprego_registado_curso'],
                ano_dados
            ))
            novos += 1
    
    if novos > 0:
        print(f"Novos registos inseridos: {novos}")
        print("Dados guardados na base de dados 'contexto_laboral.db' na tabela 'desemprego_por_curso'.")
    else:
        print("Nenhum novo registo para inserir.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    get_desemprego_por_curso()