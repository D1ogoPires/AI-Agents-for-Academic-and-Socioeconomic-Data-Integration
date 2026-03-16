import sqlite3
import pandas as pd
import unidecode
import os

DB_NAME = "dados_academicos.db"

CONCELHO_TO_NUTS = {
    # NORTE
    "porto": "Norte", "braga": "Norte", "vila real": "Norte", 
    "viana do castelo": "Norte", "braganca": "Norte", "guimaraes": "Norte",
    "matosinhos": "Norte", "maia": "Norte", "barcelos": "Norte", "chaves": "Norte",
    "mirandela": "Norte", "famalicao": "Norte", "felgueiras": "Norte",
    
    # CENTRO
    "coimbra": "Centro", "aveiro": "Centro", "leiria": "Centro", "viseu": "Centro",
    "covilha": "Centro", "guarda": "Centro", "castelo branco": "Centro",
    "tomar": "Centro", "abrantes": "Centro", "caldas da rainha": "Centro",
    "ilhavo": "Centro", "oliveira de azemeis": "Centro", "torres vedras": "Centro",
    
    # ÁREA METROPOLITANA DE LISBOA
    "lisboa": "Área Metropolitana de Lisboa", "oeiras": "Área Metropolitana de Lisboa",
    "almada": "Área Metropolitana de Lisboa", "setubal": "Área Metropolitana de Lisboa",
    "barreiro": "Área Metropolitana de Lisboa", "amadora": "Área Metropolitana de Lisboa",
    "loures": "Área Metropolitana de Lisboa", "sintra": "Área Metropolitana de Lisboa",
    "cascais": "Área Metropolitana de Lisboa", "estoril": "Área Metropolitana de Lisboa",
    
    # ALENTEJO
    "evora": "Alentejo", "beja": "Alentejo", "portalegre": "Alentejo",
    "santarem": "Alentejo",
    "rio maior": "Alentejo", 
    
    # ALGARVE
    "faro": "Algarve", "portimao": "Algarve",
    
    # ILHAS
    "ponta delgada": "Região Autónoma dos Açores", "angra do heroismo": "Região Autónoma dos Açores",
    "horta": "Região Autónoma dos Açores",
    "funchal": "Região Autónoma da Madeira"
}

INSTITUICAO_TO_LOCAL = {
    "universidade do minho": ("Braga", "Norte"),
    "universidade de tras-os-montes e alto douro": ("Vila Real", "Norte"),
    "utad": ("Vila Real", "Norte"),
    "universidade da beira interior": ("Covilhã", "Centro"),
    "ubi": ("Covilhã", "Centro"),
    "universidade do algarve": ("Faro", "Algarve"),
    "universidade dos acores": ("Ponta Delgada", "Região Autónoma dos Açores"),
    "universidade da madeira": ("Funchal", "Região Autónoma da Madeira"),
    "escola superior nautica d. henrique": ("Oeiras", "Área Metropolitana de Lisboa"),
    "atlantica": ("Oeiras", "Área Metropolitana de Lisboa"),
    "academia nacional superior de artes" : ("Lisboa", "Área Metropolitana de Lisboa"),
    "iscte": ("Lisboa", "Área Metropolitana de Lisboa"),
    "iseg": ("Lisboa", "Área Metropolitana de Lisboa"),
    "feup": ("Porto", "Norte"),
    "ist": ("Lisboa", "Área Metropolitana de Lisboa"),
    "ipca": ("Barcelos", "Norte"),
    "instituto politecnico do cavado e do ave": ("Barcelos", "Norte"),
    "escola naval": ("Almada", "Área Metropolitana de Lisboa")
}

def normalizar(texto):
    if not texto: return ""
    return unidecode.unidecode(str(texto).lower().strip())

def detetar_localizacao(nome_instituicao):
    """
    Tenta descobrir o Concelho e a NUTS II com base no nome da instituição. 
    """

    nome_norm = normalizar(nome_instituicao)

    for chave, (concelho, nuts) in INSTITUICAO_TO_LOCAL.items():
        if chave in nome_norm:
            return concelho, nuts
        
    for concelho, nuts in CONCELHO_TO_NUTS.items():
        if concelho in nome_norm:
            return concelho.title(), nuts
        
    return "Desconhecido", "Desconhecido"


def criar_tabela():
    print("A gerar tabela de mapeamento geográfico...")
    conn = sqlite3.connect(DB_NAME)

    try:
        df_inst = pd.read_sql("SELECT DISTINCT nome_instituicao FROM colocados", conn)
    except:
        print("Tabela 'colocados' não encontrada na base de dados, a tentar 'diplomados'.") 
        df_inst = pd.read_sql("SELECT DISTINCT nome_instituicao FROM diplomados", conn)

    if df_inst.empty:
        print("Nenhuma instituição encontrada na base de dados.")
        return
    
    mapeamento_data = []
    for inst in df_inst['nome_instituicao']:
        concelho, nuts = detetar_localizacao(inst)
        mapeamento_data.append({
            'nome_instituicao': inst,
            'concelho': concelho,
            'nuts': nuts
        })

    df_mapeamento = pd.DataFrame(mapeamento_data)
    df_mapeamento.to_sql('mapeamento_geografico', conn, if_exists='replace', index=False)
    print("Tabela de mapeamento geográfico criada com sucesso.")

    cursor = conn.cursor()
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_loc_inst ON mapeamento_geografico(nome_instituicao)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_loc_nuts ON mapeamento_geografico(nuts)")

    conn.close()


def sincronizar_tabelas_mapeamento():
    """
    Copia a tabela de mapeamento geográfico para outras bases de dados relevantes.
    """

    origem_db = "dados_academicos.db"
    destino_dbs = ["dados_socioeconomicos.db", "contexto_laboral.db"]
    nome_tabela = "mapeamento_geografico"

    if not os.path.exists(origem_db):
        print(f"Base de dados de origem '{origem_db}' não encontrada.")
        return
        
    try:
        conn_origem = sqlite3.connect(origem_db)
        df_mapeamento = pd.read_sql(f"SELECT * FROM {nome_tabela}", conn_origem)
        conn_origem.close()

        for db_destino in destino_dbs:
            if os.path.exists(db_destino):
                conn_dest = sqlite3.connect(db_destino)
                df_mapeamento.to_sql(nome_tabela, conn_dest, if_exists='replace', index=False)
                conn_dest.close()
                print(f"Tabela '{nome_tabela}' sincronizada com a base de dados '{db_destino}'.")
            else:
                print(f"Base de dados de destino '{db_destino}' não encontrada. Ignorando.")
        
    except Exception as e:
        print(f"Erro ao sincronizar tabelas de mapeamento: {e}")

if __name__ == "__main__":
    criar_tabela()
    sincronizar_tabelas_mapeamento()