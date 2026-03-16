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

def get_latest_diplomados_xls_url():

    page_url = "https://www.dgeec.medu.pt/art/ensino-superior/estatisticas/diplomados/652fbe07bd5c2b00958292c9"
    base_url = "https://www.dgeec.medu.pt"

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

    # Procurar links para ficheiros XLS
    for a in soup.find_all('a', href=True):
        href = a['href']
        img = a.find('img')
        texto = img['alt'] if img and img.has_attr('alt') else ''
        src = img['src'] if img and img.has_attr('src') else ''
        if (href.startswith('/api/ficheiros/') and 'Diplomados no Ensino Superior' in texto and 'xls' in src):
            full_url = base_url + href
            ano_match_url = re.search(r'(\d{4})/(\d{4})', texto)
            if ano_match_url:
                ano_dados = int(ano_match_url.group(2))
            break #guarda apenas o primeiro link encontrado

    return full_url, ano_dados

def get_latest_diplomados_xls():
    print("######################### Diplomados no Ensino Superior #########################")

    url, ano_dados = get_latest_diplomados_xls_url()

    print("Ficheiro Excel encontrado:", url)

    if not url:
        print("Não foi possível encontrar o URL do ficheiro XLS.")
        return

    # Fazer download do ficheiro XLS
    response = requests.get(url)
    response.raise_for_status()

    # Ler Excel da tabela Tabela_1.1
    df = pd.read_excel(BytesIO(response.content), sheet_name="Tabela_1.1", skiprows=1)

    # Selecionar colunas relevantes
    colunas_desejadas = [
        "Denominação do estabelecimento de ensino/unidade orgânica",
        "Denominação do curso",
        "HM"
    ]

    df_filtered = df[colunas_desejadas]

    # Agrupar por instituição e curso, somando o número de diplomados
    df_agrupado = df_filtered.groupby(
        ["Denominação do estabelecimento de ensino/unidade orgânica", "Denominação do curso"], as_index=False
        )["HM"].sum()

    # Converter a coluna "HM" para inteiro
    df_agrupado["HM"] = df_agrupado["HM"].astype(int)

    # Guardar os dados na base de dados SQLite
    conn = sqlite3.connect("dados_academicos.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS diplomados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT NOT NULL,
            nome_curso TEXT NOT NULL,
            num_diplomados INTEGER NOT NULL,
            ano_conclusao INTEGER
        );
    """)

    novos_registos = 0
    # Inserir os dados na tabela
    for _, row in df_agrupado.iterrows():
        # Verificar se o registo já existe
        query = "SELECT 1 FROM diplomados WHERE nome_instituicao = ? AND nome_curso = ? AND ano_conclusao = ?"
        cursor.execute(query, (row["Denominação do estabelecimento de ensino/unidade orgânica"],
                               row["Denominação do curso"], ano_dados))
        
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO diplomados (nome_instituicao, nome_curso, num_diplomados, ano_conclusao)
                VALUES (?, ?, ?, ?);
            """, (row["Denominação do estabelecimento de ensino/unidade orgânica"],
                row["Denominação do curso"],
                row["HM"],
                ano_dados
            ))
            novos_registos += 1
    
    if novos_registos > 0:
        print(f"Novos registos inseridos: {novos_registos}")
        print("Dados guardados na base de dados 'dados_academicos.db' na tabela 'diplomados'.")
    else:
        print("Nenhum novo registo para inserir.")

    conn.commit()
    conn.close()


def get_dados_colocados():
    print("######################### Colocados no Ensino Superior #########################")
    url = "https://www.dges.gov.pt/coloc"
    ano_atual = datetime.now().year

    # econtrar o ano mais recente disponível
    ano = ano_atual
    url_final = ""

    while ano >= ano_atual - 5:  # verificar os últimos 5 anos
        ano_curto = str(ano)[-2:]  # obter os últimos dois dígitos do ano
        url_tentativa = f"{url}/{ano}/cna{ano_curto}_1f_resultados.xls"

        response = requests.get(url_tentativa, stream=True)
            
            # Verifica se o status code é 200 (OK)
        if response.status_code == 200:
            ano_encontrado = ano
            print(f"Ficheiro encontrado para o ano de {ano}!")
            url_final = url_tentativa
            break  # Sai do loop se encontrar o ficheiro
        else:
            print(f"O URL para {ano} retornou status {response.status_code}. A recuar um ano.")
        
        ano -= 1  # Recuar um ano
        
    if not url_final:
        print("Não foi possível encontrar um ficheiro válido nos últimos 5 anos.")
        return None
    
    response_final = requests.get(url_final)
    response_final.raise_for_status()
    
    df = pd.read_excel(BytesIO(response_final.content), skiprows=4)

    colunas_desejadas = [
        "Nome da Instituição",
        "Nome do Curso",
        "Vagas Iniciais",
        "Colocados ",
        "Nota do últ. colocado (cont. geral)"
    ]

    df_filtered = df[colunas_desejadas].copy()

    df_filtered.dropna(
        subset=["Nome da Instituição", "Nome do Curso"], 
        inplace=True
    )
    
    # Vagas e Colocados: Preencher NaN's com 0 antes de converter para int
    df_filtered["Vagas Iniciais"] = df_filtered["Vagas Iniciais"].fillna(0).astype(int)
    # Usar .rename() para remover o espaço extra em 'Colocados '
    df_filtered.rename(columns={'Colocados ': 'Colocados'}, inplace=True)
    df_filtered["Colocados"] = df_filtered["Colocados"].fillna(0).astype(int)

    # Converter para float, usando 'coerce' para transformar valores inválidos em NaN
    df_filtered["Nota do últ. colocado (cont. geral)"] = pd.to_numeric(df_filtered["Nota do últ. colocado (cont. geral)"], errors='coerce').astype(float)

    conn = sqlite3.connect("dados_academicos.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS colocados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT NOT NULL,
            nome_curso TEXT NOT NULL,
            vagas_iniciais INTEGER,
            num_colocados INTEGER,
            nota_ultimo_colocado REAL,
            ano INTEGER
        );
    """)

    novos_registos = 0
    # Inserir os dados na tabela
    for _, row in df_filtered.iterrows():
        # Verificar se o registo já existe
        check = "SELECT 1 FROM colocados WHERE nome_instituicao = ? AND nome_curso = ? AND ano = ?"
        cursor.execute(check, (row["Nome da Instituição"], row["Nome do Curso"], ano_encontrado))

        if not cursor.fetchone():
            novos_registos += 1
            cursor.execute("""
            INSERT INTO colocados (
                nome_instituicao, nome_curso, vagas_iniciais, 
                num_colocados, nota_ultimo_colocado, ano
            )
            VALUES (?, ?, ?, ?, ?, ?);
        """, (
            row["Nome da Instituição"],
            row["Nome do Curso"],
            row["Vagas Iniciais"],
            row["Colocados"],
            row["Nota do últ. colocado (cont. geral)"],
            ano_encontrado
        ))
    
    if novos_registos > 0:
        print(f"Novos registos inseridos: {novos_registos}")
        print("Dados guardados na base de dados 'dados_academicos.db' na tabela 'colocados'.")
    else:
        print("Nenhum novo registo para inserir.")

    conn.commit()
    conn.close()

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

def get_conclusoes():
    print("######################### Conclusões no Ensino Superior #########################")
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

    # Procurar links para ficheiros XLS
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.endswith('.xlsx'):
            full_url = base_url + href

            ano_match_url = re.search(r'(\d{4})', href)
            if ano_match_url:
                ano_dados = int(ano_match_url.group(1))
            break #guarda apenas o primeiro link encontrado
    
    print("Ficheiro Excel encontrado:", full_url)

    
    # Fazer download do ficheiro XLS
    response = requests.get(full_url)
    response.raise_for_status()
    
    # Ler Excel da tabela
    df = pd.read_excel(BytesIO(response.content), sheet_name="Taxa de Conclusao", skiprows=4, header=0)
    colunas_desejadas = [
        "Estabelecimento",
        "UnidadeOrganica",
        "NomeCurso",
        "Grau",
        "PercentagemConclusaoTempoEsperado",
        "PercentagemConclusaoTempoEsperadoMaisUmAno",
        "PercentagemConclusaoTempoEsperadoMaisTresAnos"
    ]

    df_filtered = df[colunas_desejadas].copy()

    df_filtered.loc[:, 'nome_instituicao'] = df_filtered.apply(combine_institution_name, axis=1)

    df_filtered.dropna(
        subset=["Estabelecimento", "NomeCurso"], 
        inplace=True
    )

    # Mapeamento para nomes de colunas mais limpos na BD
    colunas_novas = {
        "NomeCurso": "nome_curso",
        "Grau": "grau",
        "PercentagemConclusaoTempoEsperado": "conclusao_tempo_normal",
        "PercentagemConclusaoTempoEsperadoMaisUmAno": "conclusao_T_mais_1",
        "PercentagemConclusaoTempoEsperadoMaisTresAnos": "conclusao_T_mais_3",
    }
    
    df_filtered.rename(columns=colunas_novas, inplace=True)

    # Conversão de Tipos
    # As percentagens são floats
    for col in ["conclusao_tempo_normal", "conclusao_T_mais_1", "conclusao_T_mais_3"]:
        df_filtered.loc[:, col] = pd.to_numeric(df_filtered[col], errors='coerce').astype(float)

    conn = sqlite3.connect("dados_academicos.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conclusoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT NOT NULL,
            nome_curso TEXT NOT NULL,
            grau TEXT,
            conclusao_tempo_normal REAL,
            conclusao_T_mais_1 REAL,
            conclusao_T_mais_3 REAL,
            ano INTEGER
        );
    """)

    novos_registos = 0
    # Inserir os dados na tabela
    for _, row in df_filtered.iterrows():
        # Verificar se o registo já existe
        check = "SELECT 1 FROM conclusoes WHERE nome_instituicao = ? AND nome_curso = ? AND grau = ? AND ano = ?"
        cursor.execute(check, (row["nome_instituicao"], row["nome_curso"], row["grau"], ano_dados))

        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO conclusoes (
                    nome_instituicao, nome_curso, grau,
                    conclusao_tempo_normal,
                    conclusao_T_mais_1, conclusao_T_mais_3, ano
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                row["nome_instituicao"],
                row["nome_curso"],
                row["grau"],
                row["conclusao_tempo_normal"],
                row["conclusao_T_mais_1"],
                row["conclusao_T_mais_3"],
                ano_dados
            ))
            novos_registos += 1
    
    if novos_registos > 0:
        print(f"Novos registos inseridos: {novos_registos}")
        print("Dados guardados na base de dados 'dados_academicos.db' na tabela 'conclusoes'.")
    else:
        print("Nenhum novo registo para inserir.")

    conn.commit()
    conn.close()
    
    

get_latest_diplomados_xls()
get_dados_colocados()
get_conclusoes()

