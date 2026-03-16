import requests
import pandas as pd
import sqlite3
import re
from io import BytesIO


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
    

def get_desemprego_por_curso_old_data():
    """
    Extrai dados de desemprego por curso a partir de ficheiro Excel antigo.q
    """
    #links usados
    # https://infocursos.medu.pt/Infocursos_2015.xlsx
    # https://infocursos.medu.pt/Infocursos_2016.xlsx
    # https://infocursos.medu.pt/Infocursos_2017.xlsx
    # https://infocursos.medu.pt/Infocursos_2018.xlsx
    # https://infocursos.medu.pt/Infocursos_2019.xlsx
    # https://infocursos.medu.pt/Infocursos_2020.xlsx
    # https://infocursos.medu.pt/Infocursos_2021.xlsx
    # https://infocursos.medu.pt/Infocursos_2022.xlsx
    # https://infocursos.medu.pt/Infocursos_2023.xlsx
    # O ficheiro de 2024 nao contem a folha "Desemprego Registado"
    link = "https://infocursos.medu.pt/Infocursos_2023.xlsx"

    response = requests.get(link)
    response.raise_for_status()

    df = pd.read_excel(BytesIO(response.content), sheet_name="Desemprego Registado", skiprows=4,header=0)

    coluna_desempregados = [c for c in df.columns if "NumeroDiplomadosDesempregados" in c][0]

    #Extrair ano
    ano_match = re.search(r'(\d{4})', coluna_desempregados)
    ano_dados = int(ano_match.group(1)) if ano_match else None

    print(f"Ano dos dados: {ano_dados}")

    colunas_desejadas = [
        "Estabelecimento",
        "UnidadeOrganica",
        "NomeCurso",
        "NumeroDiplomadosCurso",
        coluna_desempregados,
        "TaxaDesempregoRegistadoCurso"
    ]

    df_filtrado = df[colunas_desejadas].copy()

    df_filtrado.loc[:, 'nome_instituicao'] = df_filtrado.apply(combine_institution_name, axis=1)

    df_filtrado.dropna(
        subset=["Estabelecimento", "NomeCurso"], 
        inplace=True
    )

    novas_colunas = {
        "NomeCurso": "nome_curso",
        "NumeroDiplomadosCurso": "num_diplomados",
        coluna_desempregados: "num_diplomados_desempregados",
        "TaxaDesempregoRegistadoCurso": "taxa_desemprego_registado_curso"
    }

    df_filtrado.rename(columns=novas_colunas, inplace=True)

    # Conversão de Tipos
    df_filtrado['num_diplomados'] = pd.to_numeric(df_filtrado['num_diplomados'], errors='coerce').fillna(0).astype(int)
    df_filtrado['num_diplomados_desempregados'] = pd.to_numeric(df_filtrado['num_diplomados_desempregados'], errors='coerce').fillna(0).astype(int)
    df_filtrado['taxa_desemprego_registado_curso'] = pd.to_numeric(df_filtrado['taxa_desemprego_registado_curso'], errors='coerce').fillna(0).astype(float)

    conn = sqlite3.connect('contexto_laboral.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS desemprego_por_curso (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT,
            nome_curso TEXT,
            num_diplomados INTEGER,
            num_diplomados_desempregados INTEGER,
            taxa_desemprego_registado_curso REAL,
            ano INTEGER
        )
    ''')

    for _, row in df_filtrado.iterrows():
        cursor.execute('''
            INSERT INTO desemprego_por_curso (
                nome_instituicao,
                nome_curso,
                num_diplomados,
                num_diplomados_desempregados,
                taxa_desemprego_registado_curso,
                ano
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            row['nome_instituicao'],
            row['nome_curso'],
            row['num_diplomados'],
            row['num_diplomados_desempregados'],
            row['taxa_desemprego_registado_curso'],
            ano_dados
        ))

    conn.commit()
    conn.close()

def get_colocados_old_data():
    link = "https://wwwcdn.dges.gov.pt/sites/default/files/ficheiros_excel_acesso/cna14_1f_resultados.xls"
    ano = 2014

    response = requests.get(link)
    response.raise_for_status()

    df = pd.read_excel(BytesIO(response.content), skiprows=1)

    df = df.iloc[1:].copy()

    colunas_desejadas = [
        "Nome da instituição",
        "Nome do curso",
        "Vagas iniciais",
        "Colocados ",
        "Nota de candidatura do último colocado pelo contingente geral"
    ]

    df_filtered = df[colunas_desejadas].copy()

    df_filtered.dropna(
        subset=["Nome da instituição", "Nome do curso"], 
        inplace=True
    )

    df_filtered["Vagas iniciais"] = df_filtered["Vagas iniciais"].fillna(0).astype(int)
    df_filtered.rename(columns={'Colocados ': 'Colocados'}, inplace=True)
    df_filtered["Colocados"] = df_filtered["Colocados"].fillna(0).astype(int)
    df_filtered["Nota de candidatura do último colocado pelo contingente geral"] = pd.to_numeric(df_filtered["Nota de candidatura do último colocado pelo contingente geral"], errors='coerce').fillna(0).astype(float)

    conn = sqlite3.connect('dados_academicos.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS colocados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT,
            nome_curso TEXT,
            vagas_iniciais INTEGER,
            num_colocados INTEGER,
            nota_ultimo_colocado REAL,
            ano INTEGER
        );
    ''')

    for _, row in df_filtered.iterrows():
        cursor.execute('''
            INSERT INTO colocados (
                nome_instituicao,
                nome_curso,
                vagas_iniciais,
                num_colocados,
                nota_ultimo_colocado,
                ano
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            row["Nome da instituição"],
            row["Nome do curso"],
            row["Vagas iniciais"],
            row["Colocados"],
            row["Nota de candidatura do último colocado pelo contingente geral"],
            ano
        ))

    conn.commit()
    conn.close()

def get_diplomados_old_data():
    base ="https://www.dgeec.medu.pt"
    link = "api/ficheiros/65788b8e48cf33c04d6c3532"

    full_link = f"{base}/{link}"

    response = requests.get(full_link)
    response.raise_for_status()

    df = pd.read_excel(BytesIO(response.content), sheet_name="Tabela_1", skiprows=2)

    colunas_desejadas = [
        "Estabelecimento / Unidade Orgânica",
        "Denominação do Curso",
        "HM"
    ]

    df_filtered = df[colunas_desejadas].copy()

    df_agrupado = df_filtered.groupby(
        ["Estabelecimento / Unidade Orgânica", "Denominação do Curso"], as_index=False
        )["HM"].sum()
    
    df_agrupado["HM"] = df_agrupado["HM"].astype(int)

    conn = sqlite3.connect('dados_academicos.db')
    cursor = conn.cursor()


    cursor.execute('''
        CREATE TABLE IF NOT EXISTS diplomados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_instituicao TEXT,
            nome_curso TEXT,
            num_diplomados INTEGER,
            ano_conclusao INTEGER
        );
    ''')

    for _, row in df_agrupado.iterrows():
        cursor.execute('''
            INSERT INTO diplomados (
                nome_instituicao,
                nome_curso,
                num_diplomados,
                ano_conclusao
            ) VALUES (?, ?, ?, ?)
        ''', (
            row["Estabelecimento / Unidade Orgânica"],
            row["Denominação do Curso"],
            row["HM"],
            2014
        ))

    conn.commit()
    conn.close()




#if __name__ == "__main__":
    #get_desemprego_por_curso_old_data()
    #get_colocados_old_data()
    #tmp()
    #get_diplomados_old_data()
