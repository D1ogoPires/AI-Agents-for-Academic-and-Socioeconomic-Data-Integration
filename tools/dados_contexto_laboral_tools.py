import sqlite3
import pandas as pd
from crewai.tools import BaseTool

DB_NAME = "contexto_laboral.db"

class ContextoLaboralTool(BaseTool):
    """
    Ferramemta base para consultas de mercado de trabalho.
    """

    name: str = "ContextoLaboralTool"

    def _run(self, query_sql: str) -> str:
        try:
            conn = sqlite3.connect(DB_NAME)
            df = pd.read_sql_query(query_sql, conn)
            conn.close()

            if df.empty:
                return "Nenhum dado encontrado para a consulta fornecida."
            
            return f"Resultados da Base de Dados:\n{df.to_markdown(index=False)}"
        except sqlite3.OperationalError as e:
            return f"Erro na consulta SQL: {str(e)}"
        except Exception as e:
            return f"Ocorreu um erro inesperado ao executar consulta: {str(e)}" 
        
    
class DesempregoPorCursoTool(ContextoLaboralTool):
    """
    Ferramenta para verificar a taxa de empregabilidade por curso.
    Tabela: 'desemprego_por_curso'
    """

    name: str = "DesempregoPorCursoTool"
    description: str = (
        "Útil para consultar a taxa de desemprego registado por curso. "
        "Pode filtrar por nome do curso, e pode receber a localização (pode ser o nome da cidade, de uma instituição, ou nome da região NUTS)). "
        "Retorna o número de diplomados, número de diplomados desempregados e a taxa de desemprego registado."
    )

    def _run(self, curso: str, localizacao: str = None) -> str:
        filtro_loc = ""
        if localizacao:
            loc = localizacao.strip().lower()
            filtro_loc = f"""
                AND (
                    t1.nome_instituicao LIKE '%{loc}%' OR
                    t2.concelho LIKE '%{loc}%' OR
                    t2.nuts LIKE '%{loc}%'
                )
            """

        sql = f"""
            SELECT 
                t1.nome_instituicao, 
                t1.nome_curso, 
                t1.num_diplomados,
                t1.num_diplomados_desempregados,
                t1.taxa_desemprego_registado_curso,
                MAX(t1.ano) as ano
            FROM desemprego_por_curso t1
            LEFT JOIN mapeamento_geografico t2 ON t1.nome_instituicao = t2.nome_instituicao
            WHERE t1.num_diplomados > 0 
                AND t1.nome_curso LIKE '%{curso.strip()}%'
                {filtro_loc}
            GROUP BY t1.nome_instituicao, t1.nome_curso
            ORDER BY t1.taxa_desemprego_registado_curso DESC
            LIMIT 20;
        """

        return super()._run(sql)


    
contexto_laboral_tools = [
    DesempregoPorCursoTool()
    ]

        