import sqlite3
import pandas as pd
from crewai.tools import BaseTool

# base de dados
DB_NAME = 'dados_academicos.db'

class DadosAcademicosTool(BaseTool):
    '''
    Ferramenta base para consultar a base de dados SQLite sobre dados académicos.
    Não deve ser usada diretamente, mas sim herdada pelas ferramentas específicas.
    '''

    name: str = "DadosAcademicosTool"

    def _run(self, query_sql: str) -> str:
        '''
        Executa uma consulta SQL e retorna o resultado em formato de string.
        '''
        try:
            # Conectar à base de dados SQLite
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
        

class NotaTool(DadosAcademicosTool):
    """
    Ferramenta para consultar a nota de último colocado (nota de ingresso) 
    para um curso ou instituição específica.
    Tabela: 'colocados'
    """
    name: str = "NotaChecker"
    description: str = (
        "Útil para consultar a nota de último colocado ('nota_ultimo_colocado'), vagas e número de colocados "
        "na tabela 'colocados'. "
        "Parametros: curso, localização(opcional)"
        "Exemplo: curso= 'Engenharia Informática', localização= 'Lisboa', vai encontrar instituiçoes em lisboa que oferecem o curso de engenharia informática." 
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
                t2.concelho,
                t1.nome_curso, 
                t1.vagas_iniciais,
                t1.num_colocados,
                t1.nota_ultimo_colocado,
                MAX(t1.ano) as ano  
            FROM colocados t1
            LEFT JOIN mapeamento_geografico t2 ON t1.nome_instituicao = t2.nome_instituicao 
            WHERE 
                nome_curso LIKE '%{curso.strip()}%'
                {filtro_loc}
            """
        
        sql += " GROUP BY t1.nome_instituicao, t1.nome_curso "
        sql += "ORDER BY t1.ano DESC, t1.nota_ultimo_colocado DESC LIMIT 20;"
        
        return super()._run(sql) # Chama o método _run da classe base


class TaxaConclusaoTool(DadosAcademicosTool):
    """
    Ferramenta para buscar as taxas de conclusão por curso.
    Tabela: 'conclusoes'
    """
    name: str = "TaxaConclusaoChecker"
    description: str = (
        "Útil para consultar a taxa de conclusão ('conclusao_tempo_normal', 'conclusao_T_mais_1', 'conclusao_T_mais_3') "
        "na tabela 'conclusoes'. Requer o nome completo do CURSO e/ou localização. "
        "Use esta tool para analisar a eficiência do curso e o tempo de conclusão."
    )

    def _run(self, curso: str, localizacao: str = None) -> str:

        filtro_loc = ""
        if localizacao:
            loc = localizacao.strip()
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
            t2.concelho,
            t1.nome_curso, 
            t1.conclusao_tempo_normal, 
            t1.conclusao_T_mais_1, 
            t1.conclusao_T_mais_3
        FROM conclusoes t1
        LEFT JOIN mapeamento_geografico t2 ON t1.nome_instituicao = t2.nome_instituicao 
        WHERE 
            nome_curso LIKE '%{curso.strip()}%'
            {filtro_loc}
        """
        
        sql += " GROUP BY t1.nome_instituicao, t1.nome_curso "
        sql += "ORDER BY t1.ano DESC, t1.conclusao_tempo_normal DESC LIMIT 20;" # Limita o resultado para evitar sobrecarga

        return super()._run(sql)

class TopDiplomadosTool(DadosAcademicosTool):
    """
    Ferramenta para identificar os cursos com o maior número de diplomados.
    Tabela: 'diplomados'
    """
    name: str = "TopDiplomadosAggregator"
    description: str = (
        "Útil para consultar o ranking de cursos ou instituições com maior número de diplomados. "
        "Deve ser usada para perguntas sobre 'cursos mais populares', 'maior número de graduados' ou 'rankings'."
        "Parâmetros: 'curso' (opcional - filtra por nome do curso), 'localizacao' (opcional - filtra por cidade/região/instituição). "
        "Retorna o top 15 ordenado por número de diplomados."
    )

    def _run(self, curso: str = None, localizacao: str = None) -> str:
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
            t2.concelho,
            t1.nome_curso,
            t1.num_diplomados,
            MAX(t1.ano_conclusao) as ano
        FROM diplomados t1
        LEFT JOIN mapeamento_geografico t2 ON t1.nome_instituicao = t2.nome_instituicao
        WHERE 
            nome_curso LIKE '%{curso.strip()}%'
            {filtro_loc}
        GROUP BY t1.nome_instituicao, t1.nome_curso
        ORDER BY t1.num_diplomados DESC 
        LIMIT 15;
        """

        return super()._run(sql)
    
class perfilEstudanteTool(DadosAcademicosTool):
    """
    Ferramenta para gerir e recuperar o contexto individual do estudante 
    (notas, disciplinas, area de formação) fornecido pelo utilizador para fins de personalização.
    """
    name: str = "PerfilEstudanteTool"
    description: str = (
        "Útil para armazenar e recuperar o perfil académico individual do utilizador (média, disciplinas, area de formação) "
        "para que o agente possa compará-lo com as estatísticas de curso (Notas, Taxa de Sucesso). "
        "Use sempre esta tool quando o utilizador fornece dados pessoais de notas ou área de formação. "
        "Parâmetros: 'media_notas' (float), 'disciplinas' (str, lista separada por vírgulas)."
    )

    # Variáveis de estado (simulam uma sessão de utilizador)
    media_notas: float = None
    disciplinas: str = None
    area_formacao: str = None

    def _run(self, media_notas: float = None, disciplinas: str = None, area_formacao: str = None) -> str:
        # Atualiza o perfil do estudante se os parâmetros forem fornecidos
        if media_notas is not None:
            self.media_notas = media_notas
        if disciplinas is not None:
            self.disciplinas = disciplinas
        if area_formacao is not None:
            self.area_formacao = area_formacao
        
        if self.media_notas is None and self.disciplinas is None and self.area_formacao is None:
            return "Contexto do perfil do estudante não definido."
        
        output = "Contexto do perfil do estudante:\n"
        if self.media_notas is not None:
            output += f"- Média de Notas: {self.media_notas}\n"
        if self.disciplinas is not None:
            output += f"- Disciplinas: {self.disciplinas}\n"
        if self.area_formacao is not None:
            output += f"- Área de Formação: {self.area_formacao}\n"
        
        return output
    
# Lista de todas as ferramentas disponíveis
academic_tools = [
    NotaTool(),
    TaxaConclusaoTool(),
    TopDiplomadosTool(),
    perfilEstudanteTool()
]


if __name__ == '__main__':
    nota_tool = NotaTool()
    resultado = nota_tool._run(curso="Medicina", instituicao="Universidade de Lisboa")
    print(f"Resultado NotaChecker:\n{resultado}\n")

    # Exemplo de Teste da TaxaConclusaoTool
    taxa_conclusao_tool = TaxaConclusaoTool()
    resultado = taxa_conclusao_tool._run(curso="Gestão")
    print(f"Resultado TaxaConclusaoChecker:\n{resultado}\n")

    # Exemplo de Teste da TopDiplomadosTool
    top_diplomados_tool = TopDiplomadosTool()
    resultado = top_diplomados_tool._run(curso="Engenharia Informática")
    print(f"Resultado TopDiplomadosAggregator:\n{resultado}")