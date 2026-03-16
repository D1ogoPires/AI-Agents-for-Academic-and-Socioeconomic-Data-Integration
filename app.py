import os

os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"

import streamlit as st
import pandas as pd
import sqlite3
import time
import plotly.express as px

from agente_orquestrador import main_orchestrator

st.set_page_config(page_title="Agente Orquestrador", layout="wide")

def get_unique_values(tabela, coluna, conn):
    """Obtém lista única de valores para os filtros (ex: lista de cursos)."""
    try:
        query = f"SELECT DISTINCT {coluna} FROM {tabela} ORDER BY {coluna}"
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df[coluna].tolist()
    except Exception:
        return []

def get_cursos_disponiveis(instituicao, conn):
    """Dado uma instituição, retorna a lista de cursos disponíveis."""
    try:
        if not instituicao:
            return []
        
        placeholders = ','.join(['?'] * len(instituicao))
        query = f"""
            SELECT DISTINCT nome_curso 
            FROM desemprego_por_curso 
            WHERE nome_instituicao IN ({placeholders})
            ORDER BY nome_curso
        """
        df = pd.read_sql_query(query, conn, params=instituicao)
        conn.close()
        return df['nome_curso'].tolist()
    except Exception:
        return []
    
def get_cursos_disponiveis_colocados(instituicao, conn):
    """Dado uma instituição, retorna a lista de cursos disponíveis."""
    try:
        if not instituicao:
            return []
        
        placeholders = ','.join(['?'] * len(instituicao))
        query = f"""
            SELECT DISTINCT nome_curso 
            FROM colocados 
            WHERE nome_instituicao IN ({placeholders})
            ORDER BY nome_curso
        """
        df = pd.read_sql_query(query, conn, params=instituicao)
        conn.close()
        return df['nome_curso'].tolist()
    except Exception:
        return []
    
def get_cursos_disponiveis_diplomados(instituicao, conn):
    """Dado uma instituição, retorna a lista de cursos disponíveis."""
    try:
        if not instituicao:
            return []
        
        placeholders = ','.join(['?'] * len(instituicao))
        query = f"""
            SELECT DISTINCT nome_curso 
            FROM diplomados 
            WHERE nome_instituicao IN ({placeholders})
            ORDER BY nome_curso
        """
        df = pd.read_sql_query(query, conn, params=instituicao)
        conn.close()
        return df['nome_curso'].tolist()
    except Exception:
        return []


def get_rendas_history(regioes):
    """Busca histórico de rendas para as regiões selecionadas."""
    if not regioes: return pd.DataFrame()
    
    placeholders = ','.join(['?'] * len(regioes))
    query = f"""
        SELECT regiao, valor, ano, trimestre, 
               CAST(ano AS TEXT) || '-T' || CAST(trimestre AS TEXT) as periodo_lbl
        FROM valor_rendas 
        WHERE regiao IN ({placeholders})
        ORDER BY ano, trimestre
    """
    conn = sqlite3.connect('dados_socioeconomicos.db')
    df = pd.read_sql_query(query, conn, params=regioes)
    conn.close()
    return df


def get_desemprego_por_curso_history(cursos, instituicoes):
    """Busca histórico de desemprego para os cursos selecionados."""
    if not cursos: return pd.DataFrame()
    
    placeholders = ','.join(['?'] * len(cursos))
    placeholders_inst = ','.join(['?'] * len(instituicoes)) if instituicoes else ''
    query = f"""
        SELECT nome_curso, taxa_desemprego_registado_curso, ano
        FROM desemprego_por_curso 
        WHERE nome_curso IN ({placeholders})
        AND nome_instituicao IN ({placeholders_inst})
        ORDER BY ano
    """
    conn = sqlite3.connect('contexto_laboral.db')
    df = pd.read_sql_query(query, conn, params=cursos + instituicoes)
    conn.close()
    return df

def get_desemprego_por_regiao_history(regioes, genero):
    """Busca histórico de desemprego por região."""
    if not regioes: return pd.DataFrame()
    placeholders = ','.join(['?'] * len(regioes))

    query = f"""
        SELECT regiao, {genero} as taxa_desemprego, ano, trimestre,
                CAST(ano AS TEXT) || '-T' || CAST(trimestre AS TEXT) as periodo_lbl
        FROM taxa_desemprego
        WHERE regiao IN ({placeholders})
        ORDER BY ano
    """
    conn = sqlite3.connect('dados_socioeconomicos.db')
    df = pd.read_sql_query(query, conn, params=regioes)
    conn.close()
    return df

def get_redimento_history(regioes, setor):
    """Busca histórico de rendimento por região e setor."""
    if not regioes: return pd.DataFrame()
    placeholders = ','.join(['?'] * len(regioes))

    query = f"""
        SELECT regiao, {setor} as rendimento, ano, trimestre,
                CAST(ano AS TEXT) || '-T' || CAST(trimestre AS TEXT) as periodo_lbl
        FROM rendimento_medio
        WHERE regiao IN ({placeholders})
        ORDER BY ano
    """
    conn = sqlite3.connect('dados_socioeconomicos.db')
    df = pd.read_sql_query(query, conn, params=regioes)
    conn.close()
    return df

def get_nivel_escolaridade_history(regioes, ciclo):
    """Busca histórico de nível de escolaridade por região e ciclo."""
    
    if not regioes: return pd.DataFrame()
    placeholders = ','.join(['?'] * len(regioes))
    
    query = f"""
        SELECT regiao, {ciclo} as nivel_escolaridade, ano, trimestre,
                CAST(ano AS TEXT) || '-T' || CAST(trimestre AS TEXT) as periodo_lbl
        FROM nivel_escolaridade
        WHERE regiao IN ({placeholders})
        ORDER BY ano
    """
    conn = sqlite3.connect('dados_socioeconomicos.db')
    df = pd.read_sql_query(query, conn, params=regioes)
    conn.close()
    return df

def get_colocados_history(instituicoes, cursos):
    """Busca histórico de colocados para as instituições e cursos selecionados."""
    if not cursos: return pd.DataFrame()
    
    placeholders = ','.join(['?'] * len(cursos))
    placeholders_inst = ','.join(['?'] * len(instituicoes)) if instituicoes else ''
    query = f"""
        SELECT nome_instituicao, nome_curso, vagas_iniciais, num_colocados, nota_ultimo_colocado, ano
        FROM colocados 
        WHERE nome_curso IN ({placeholders})
        AND nome_instituicao IN ({placeholders_inst})
        ORDER BY ano
    """
    conn = sqlite3.connect('dados_academicos.db')
    df = pd.read_sql_query(query, conn, params=cursos + instituicoes)
    conn.close()
    return df

def get_diplomados_history(instituicoes, cursos):
    """Busca histórico de diplomados para as instituições e cursos selecionados."""
    if not cursos: return pd.DataFrame()

    placeholders = ','.join(['?'] * len(cursos))
    placeholders_inst = ','.join(['?'] * len(instituicoes)) if instituicoes else ''
    query = f"""
        SELECT nome_instituicao, nome_curso, num_diplomados, ano_conclusao
        FROM diplomados 
        WHERE nome_curso IN ({placeholders})
        AND nome_instituicao IN ({placeholders_inst})
        ORDER BY ano_conclusao
    """
    conn = sqlite3.connect('dados_academicos.db')
    df = pd.read_sql_query(query, conn, params=cursos + instituicoes)
    conn.close()
    return df

    

with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4762/4762311.png", width=100)
    st.title("Perfil do Estudante")
    st.markdown("Defina o seu contexto para ajudar a IA.")

    media_aluno = st.number_input(
        "Média Atual (Valores)",
        min_value=0.0,
        max_value=20.0,
        value=None,
        step=0.1,
        )
    area_interesse = st.selectbox("Área de Interesse", ["Engenharia", "Saúde", "Gestão", "Artes", "Direito"], index=None)
    regiao_pref = st.selectbox("Região Preferida", ["Norte", "Centro", "Lisboa", "Alentejo", "Algarve", "Península de Setúbal", "Região Autónoma da Madeira", "Região Autónoma dos Açores", "Oeste e Vale do Tejo"], index=None)

#tabs
tab1, tab2 = st.tabs(["Chat com o Agente", "Dashboard de Análise"])

with tab1:
    st.header("Assistente de Decisão")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Faça a sua pergunta sobre cursos, universidades, rendimentos ou desemprego."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("A processar..."):
                contexto = f"Contexto: Média do aluno: {media_aluno}, Área de Interesse: {area_interesse}, Região Preferida: {regiao_pref}."
                pergunta_com_contexto = f"{contexto} {prompt}"
                resposta = main_orchestrator(pergunta_com_contexto)
                st.markdown(resposta)
        
        st.session_state.messages.append({"role": "assistant", "content": resposta})

with tab2:
    st.header("Dashboard de Análise")

    tipo_analise = st.selectbox(
        "Selecione o Indicador para Análise:",
        ["Rendas", "Desemprego por Curso", "Desemprego por Região", "Rendimento", "Nível de Escolaridade", "Colocados", "Diplomados"],
    )

    if "Rendas" in tipo_analise:
        col1, col2 = st.columns([1, 3])
        
        with col1:
            # Filtro dinâmico
            regioes_disponiveis = get_unique_values("valor_rendas", "regiao", sqlite3.connect('dados_socioeconomicos.db'))
            escolha_regioes = st.multiselect("Comparar Regiões/Municípios:", regioes_disponiveis)
        
        with col2:
            if escolha_regioes:
                df_rendas = get_rendas_history(escolha_regioes)
                if not df_rendas.empty:
                    # Gráfico Interativo com Plotly
                    fig = px.line(df_rendas, x="periodo_lbl", y="valor", color="regiao", markers=True,
                                  title="Evolução do Preço da Habitação por m²",
                                  labels={"valor": "Preço (€/m²)", "periodo_lbl": "Trimestre", "regiao": "Região"})
                    st.plotly_chart(fig, use_container_width=True)
                    
                    with st.expander("Ver Dados Brutos"):
                        st.dataframe(df_rendas)
                else:
                    st.warning("Sem dados históricos suficientes para as regiões selecionadas.")
            else:
                st.info("Selecione pelo menos uma região para ver o gráfico.")

    elif "Diplomados" in tipo_analise:
        col1, col2 = st.columns([1, 3])
        
        with col1:
            instituicoes_disponiveis = get_unique_values("diplomados", "nome_instituicao", sqlite3.connect('dados_academicos.db'))
            escolha_instituicoes = st.multiselect("Filtrar por Instituição:", instituicoes_disponiveis)
            cursos_disponiveis = get_cursos_disponiveis_diplomados(escolha_instituicoes, sqlite3.connect('dados_academicos.db'))
            escolha_cursos = st.multiselect("Comparar Cursos:", cursos_disponiveis)
        
        with col2:
            if escolha_cursos:
                df_diplomados = get_diplomados_history(escolha_instituicoes, escolha_cursos)
                if not df_diplomados.empty:
                    fig = px.line(df_diplomados, x="ano_conclusao", y="num_diplomados", color="nome_curso", markers=True,
                                  title="Evolução do Número de Diplomados Colocados",
                                  labels={"num_diplomados": "Número de Diplomados Colocados", "ano_conclusao": "Ano", "nome_curso": "Curso"})
                    fig.update_xaxes(dtick=1)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    with st.expander("Ver Dados Brutos"):
                        st.dataframe(df_diplomados)
                else:
                    st.warning("Sem dados históricos suficientes para os cursos selecionados.")
            else:
                st.info("Selecione pelo menos um curso para ver o gráfico.")

    elif "Colocados" in tipo_analise:
        col1, col2 = st.columns([1, 3])
        with col1:
            instituicoes_disponiveis = get_unique_values("colocados", "nome_instituicao", sqlite3.connect('dados_academicos.db'))
            escolha_instituicoes = st.multiselect("Filtrar por Instituição:", instituicoes_disponiveis)
            cursos_disponiveis = get_cursos_disponiveis_colocados(escolha_instituicoes, sqlite3.connect('dados_academicos.db'))
            escolha_cursos = st.multiselect("Comparar Cursos:", cursos_disponiveis)

            escolha_subindicador = st.selectbox("Subindicador:", ["Número de Colocados", "Vagas Iniciais", "Nota do Último Colocado"], index=0)

        with col2:
            if escolha_cursos:
                df_colocados = get_colocados_history(escolha_instituicoes, escolha_cursos)
                if not df_colocados.empty:
                    if escolha_subindicador == "Número de Colocados":
                        y_col = "num_colocados"
                    elif escolha_subindicador == "Vagas Iniciais":
                        y_col = "vagas_iniciais"
                    else:
                        y_col = "nota_ultimo_colocado"

                    fig = px.line(df_colocados, x="ano", y=y_col, color="nome_curso", markers=True,
                                  title="Evolução do Número de Colocados por Curso",
                                  labels={y_col: escolha_subindicador, "ano": "Ano", "nome_curso": "Curso"})
                    fig.update_xaxes(dtick=1)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    with st.expander("Ver Dados Brutos"):
                        st.dataframe(df_colocados)
                else:
                    st.warning("Sem dados históricos suficientes para os cursos selecionados.")
            else:
                st.info("Selecione pelo menos um curso para ver o gráfico.")

    elif "Rendimento" in tipo_analise:
        col1, col2 = st.columns([1, 3])

        with col1:
            regioes_disponiveis = get_unique_values("rendimento_medio", "regiao", sqlite3.connect('dados_socioeconomicos.db'))
            escolha_regioes = st.multiselect("Comparar Regiões:", regioes_disponiveis)
            setor = st.selectbox("Setor:", ["Setor Primário", "Setor Secundário", "Setor Terciário", "Total"], index=3)

        
        with col2:
            if escolha_regioes:
                setor_filtro = ""
                if setor == "Setor Primário":
                    setor_filtro = "setor_1"
                elif setor == "Setor Secundário":
                    setor_filtro = "setor_2"
                elif setor == "Setor Terciário":
                    setor_filtro = "setor_3"
                else:
                    setor_filtro = "total"

                df_rendimento = get_redimento_history(escolha_regioes, setor_filtro)
                if not df_rendimento.empty:
                    fig = px.line(df_rendimento, x="periodo_lbl", y="rendimento", color="regiao", markers=True,
                                  title=f"Evolução do Rendimento Médio ({setor})",
                                  labels={"rendimento": "Rendimento (€)", "periodo_lbl": "Trimestre", "regiao": "Região"})
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.warning("Dados não encontrados para as regiões selecionadas.")
            else:
                st.info("Selecione pelo menos uma região para ver o gráfico.")        
                
    
    elif "Desemprego por Curso" in tipo_analise:
        col1, col2 = st.columns([1, 3])
        
        with col1:
            instituicoes_disponiveis = get_unique_values("desemprego_por_curso", "nome_instituicao", sqlite3.connect('contexto_laboral.db'))
            escolha_instituicoes = st.multiselect("Filtrar por Instituição:", instituicoes_disponiveis)
            cursos_disponiveis = get_cursos_disponiveis(escolha_instituicoes, sqlite3.connect('contexto_laboral.db'))
            escolha_cursos = st.multiselect("Comparar Cursos:", cursos_disponiveis)
            
        with col2:
            if escolha_cursos:
                df_desemprego = get_desemprego_por_curso_history(escolha_cursos, escolha_instituicoes)
                if not df_desemprego.empty:
                    fig = px.line(df_desemprego, x="ano", y="taxa_desemprego_registado_curso", color="nome_curso", markers=True,
                                  title="Evolução da Taxa de Desemprego (IEFP)",
                                  labels={"taxa_desemprego_registado_curso": "Taxa de Desemprego (%)", "ano": "Ano", "nome_curso": "Curso"})
                    # Forçar o eixo X a mostrar apenas anos inteiros
                    fig.update_xaxes(dtick=1)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.warning("Dados não encontrados para os cursos selecionados.")
            else:
                st.info("Selecione um curso para analisar.")

    elif "Desemprego por Região" in tipo_analise:
        col1, col2 = st.columns([1, 3])

        with col1:
            regioes_disponiveis = get_unique_values("taxa_desemprego", "regiao", sqlite3.connect('dados_socioeconomicos.db'))
            escolha_regioes = st.multiselect("Regiões:", regioes_disponiveis)
            escolha_genero = st.selectbox("Género:", ["Ambos", "Masculino", "Feminino"], index=0)

        with col2:
            if escolha_regioes:
                genero_filter = ""
                if escolha_genero == "Ambos":
                    genero_filter = "taxa_HM"
                elif escolha_genero == "Masculino":
                    genero_filter = "taxa_Homem"
                else:
                    genero_filter = "taxa_Mulher"

                df_desemprego_regiao = get_desemprego_por_regiao_history(escolha_regioes, genero_filter)
                if not df_desemprego_regiao.empty:
                    fig = px.line(df_desemprego_regiao, x="periodo_lbl", y="taxa_desemprego", color="regiao", markers=True,
                                  title=f"Evolução da Taxa de Desemprego ({escolha_genero})",
                                  labels={"taxa_desemprego": "Taxa de Desemprego (%)", "periodo_lbl": "Trimestre", "regiao": "Região"})
                    fig.update_xaxes(dtick=1)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.warning("Dados não encontrados para as regiões selecionadas.")
            else:
                st.info("Selecione pelo menos uma região para ver o gráfico.")

    elif "Nível de Escolaridade" in tipo_analise:
        col1, col2 = st.columns([1, 3])

        with col1:
            regioes_disponiveis = get_unique_values("nivel_escolaridade", "regiao", sqlite3.connect('dados_socioeconomicos.db'))
            escolha_regioes = st.multiselect("Regiões:", regioes_disponiveis)
            ciclo_ensino = st.selectbox("Ciclo de Ensino:", ["Nenhum","1º Ciclo", "2º Ciclo", "3º Ciclo", "Secundário", "Superior"])

        with col2:
            if escolha_regioes:
                ciclo_filtro = ""
                if ciclo_ensino == "Nenhum":
                    ciclo_filtro = "NE_Nenhum"
                elif ciclo_ensino == "1º Ciclo":
                    ciclo_filtro = "NE_Básico_1_Ciclo"
                elif ciclo_ensino == "2º Ciclo":
                    ciclo_filtro = "NE_Básico_2_Ciclo"
                elif ciclo_ensino == "3º Ciclo":
                    ciclo_filtro = "NE_Básico_3_Ciclo"
                elif ciclo_ensino == "Secundário":
                    ciclo_filtro = "NE_Secundário"
                elif ciclo_ensino == "Superior":
                    ciclo_filtro = "NE_Superior"
                df_escolaridade = get_nivel_escolaridade_history(escolha_regioes, ciclo_filtro)
                if not df_escolaridade.empty:
                    fig = px.line(df_escolaridade, x="periodo_lbl", y="nivel_escolaridade", color="regiao", markers=True,
                                  title=f"Evolução do Nível de Escolaridade ({ciclo_ensino})",
                                  labels={"nivel_escolaridade": "Nível de Escolaridade (milhares)", "periodo_lbl": "Trimestre", "regiao": "Região"})
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.warning("Dados não encontrados para as regiões selecionadas.")
            else:
                st.info("Selecione pelo menos uma região para ver o gráfico.")