import sqlite3
import pandas as pd
import numpy as np
from crewai.tools import BaseTool

class AnaliseTendenciaTool(BaseTool):
    """
    Ferramenta universal para calcular tendências e fazer previsões simples baseadas no histórico.
    Suporta: Desemprego por curso, desemprego por região, rendimento, Rendas, notas dos colocados, diplomados.
    """

    name: str = "AnaliseTendenciaTool"

    description: str = (
        "Útil para responder a perguntas sobre 'tendência', 'evolução', 'futuro' ou 'previsão'. "
        "Calcula a variação histórica e projeta o próximo valor. "
        "Parâmetros: "
        "- 'indicador': O tipo de dado ('desemprego_por_curso', 'taxa_desemprego_regional', 'rendimento', 'rendas', 'notas_colocados', 'diplomados'). "
        "- 'filtro': O nome da região a analisar."
    )

    def _run(self, indicador: str, filtro: str, instituicao: str = None) -> str:
        try:

            filtro_inst = f" AND nome_instituicao LIKE '%{instituicao.strip()}%'" if instituicao else ""
            
            if indicador.lower() == 'desemprego_por_curso':
                conn = sqlite3.connect('contexto_laboral.db')
                query = f"""
                    SELECT  ano as tempo, taxa_desemprego_registado_curso as valor
                    FROM desemprego_por_curso 
                    WHERE nome_curso LIKE '%{filtro.strip()}%' {filtro_inst}
                    ORDER BY ano ASC;
                """
                unidade = '%'
                label = 'Taxa de Desemprego por Curso'
            elif indicador.lower() == 'taxa_desemprego_regional':
                conn = sqlite3.connect('dados_socioeconomicos.db')
                query = f"""
                    SELECT (ano + (trimestre * 0.25)) as tempo, taxa_HM as valor, trimestre, ano
                    FROM taxa_desemprego
                    WHERE regiao LIKE '%{filtro.strip()}%'
                    ORDER BY ano ASC, trimestre ASC;
                """
                unidade = '%'
                label = 'Taxa de Desemprego Regional'
            elif indicador.lower() == 'rendas':
                conn = sqlite3.connect('dados_socioeconomicos.db')
                query = f"""
                    SELECT (ano + (trimestre * 0.25)) as tempo, trimestre, valor, ano
                    FROM valor_rendas 
                    WHERE regiao LIKE '%{filtro.strip()}%'
                    ORDER BY ano ASC, trimestre ASC;
                """
                unidade = 'euros/m2'
                label = 'Valor das Rendas'
            elif indicador.lower() == 'rendimento':
                conn = sqlite3.connect('dados_socioeconomicos.db')
                query = f"""
                    SELECT ano, trimestre, total as valor
                    FROM rendimento_medio
                    WHERE regiao LIKE '%{filtro.strip()}%'
                    ORDER BY ano DESC, trimestre DESC;
                """
                unidade = 'euros'
                label = 'Rendimento Médio'
            elif indicador.lower() == 'colocados':
                conn = sqlite3.connect('dados_academicos.db')
                query = f"""
                    SELECT ano as tempo, nota_ultimo_colocado as valor 
                    FROM colocados 
                    WHERE nome_curso LIKE '%{filtro.strip()}%' {filtro_inst}
                    ORDER BY ano ASC
                """
                unidade = "valores"
                label = "Nota do Último Colocado"
            elif indicador.lower() == 'diplomados':
                conn = sqlite3.connect('dados_academicos.db')
                query = f"""
                    SELECT ano_conclusao as tempo, num_diplomados as valor 
                    FROM diplomados 
                    WHERE nome_curso LIKE '%{filtro.strip()}%' {filtro_inst}
                    ORDER BY ano_conclusao ASC
                """
                unidade = "número de diplomados"
                label = "Número de Diplomados"
            else:
                return "Indicador desconhecido."
            
            df = pd.read_sql_query(query, conn)
            conn.close()

            if df.empty:
                return f"Não foram encontrados dados históricos para '{filtro}' no indicador '{indicador}'."
        
            if len(df) < 2:
                return (f"Dados encontrados para '{filtro}', são insuficientes para prever tendência "
                        f"(Apenas 1 registo: {df.iloc[0]['valor']} {unidade}).")
            
            x = np.arange(len(df))
            y = df['valor'].values

            m, b = np.polyfit(x, y, 1)

            valor_inicial = df['valor'].iloc[0]
            valor_final = df['valor'].iloc[-1]

            proximo_x = len(df)
            previsao = (m * proximo_x) + b

            if indicador in ['desemprego_por_curso']:
                previsao = max(0, min(100, previsao))
            elif indicador == 'notas':
                previsao = max(0, min(200, previsao))
            elif previsao < 0:
                previsao = 0

            if m > 0.05:  # Limite de sensibilidade para não considerar ruído como tendência
                tendencia = "CRESCENTE"
                desc_tendencia = "a aumentar"
            elif m < -0.05:
                tendencia = "DECRESCENTE"
                desc_tendencia = "a diminuir"
            else:
                tendencia = "ESTÁVEL"
                desc_tendencia = "estabilizado"

            if indicador == 'rendas':
                periodo_str = f"{int(df['ano'].iloc[0])} a {int(df['ano'].iloc[-1])}"
            else:
                periodo_str = f"{int(df['tempo'].iloc[0])} a {int(df['tempo'].iloc[-1])}"

            relatorio = (
                f"### Análise Preditiva: {label} ({filtro})\n"
                f"- **Período Analisado:** {periodo_str} ({len(df)} pontos de dados)\n"
                f"- **Valor Inicial:** {valor_inicial:.2f} {unidade}\n"
                f"- **Valor Atual:** {valor_final:.2f} {unidade}\n"
                f"- **Tendência Identificada:** {tendencia} (Variação média de {m:.2f} {unidade} por período)\n"
                f"- **PREVISÃO (Próximo Ciclo):** Estima-se que o valor atinja **{previsao:.2f} {unidade}** se a tendência atual se mantiver."
            )

            return relatorio
        except Exception as e:
            return f"Erro interno na ferramenta de predição: {str(e)}"
        
predictive_tool = [AnaliseTendenciaTool()]

