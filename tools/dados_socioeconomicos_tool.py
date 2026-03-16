import sqlite3
import pandas as pd
from crewai.tools import BaseTool
import unidecode

# base de dados
DB_NAME = 'dados_socioeconomicos.db'

NUTS = {
    "lisboa": "Grande Lisboa",
    "porto": "Norte",
    "coimbra": "Centro",
    "faro": "Algarve",
    "viseu": "Centro",
    "beja": "Alentejo",
    "setubal": "Área Metropolitana de Lisboa",
    "braga": "Norte",
    "aveiro": "Centro",
    "leiria": "Centro",
    "santarem": "Centro",
    "guarda": "Centro",
    "castelo branco": "Centro",
    "viana do castelo": "Norte",
    "vila real": "Norte",
    "braganca": "Norte",
    "evora": "Alentejo",
    "portalegre": "Alentejo",
    "madeira": "Região Autónoma da Madeira",
    "funchal": "Região Autónoma da Madeira",
    "acores": "Região Autónoma dos Açores",
    "ponta delgada": "Região Autónoma dos Açores",
    "covilha": "Centro",
    "guimaraes": "Norte",
    "barcelos": "Norte",
    "maia": "Norte",
    "matosinhos": "Norte"
}

NUTS_II = ["Norte", "Algarve", "Centro", "Grande Lisboa", "Península de Setúbal", "Alentejo", "Oeste e Vale do Tejo", "Região Autónoma da Madeira", "Região Autónoma dos Açores"]

def resolve_nuts_from_city(city: str) -> str:
    """
    Resolve o nome da região NUTS a partir do nome da cidade ou distrito fornecido.
    """
    city_normalized = unidecode.unidecode(city)
    city_lower = city_normalized.strip().lower()
    return NUTS.get(city_lower, "Região Desconhecida")

class DadosSocioeconomicosTool(BaseTool):
    """
    Ferramenta base para consultar a base de dados SQLite sobre dados socioeconómicos.
    Não deve ser usada diretamente, mas sim herdada pelas ferramentas específicas.
    """

    name: str = "DadosSocioeconomicosTool"

    def _run(self, query_sql: str) -> str:
        """
        Executa uma consulta SQL e retorna o resultado em formato de string.
        """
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
        

class DesempregoRegionalTool(DadosSocioeconomicosTool):
    """
    Ferramenta para consultar a taxa de desemprego por região NUTS.
    Tabela: 'taxa_desemprego'
    """

    name: str = "DesempregoRegionalTool"

    description: str = (
        "Útil para consultar a taxa de desemprego "
        "na tabela 'taxa_desemprego'. Deve receber localização (pode ser nome da cidade, de uma instituição, ou nome da região NUTS). "
        "Retorna a taxa de desemprego."
    )

    def _run(self, localizacao: str) -> str:
        filtro = localizacao.strip()

        sql = f"""
            SELECT 
                t1.nuts_code, 
                t1.regiao, 
                t1.taxa_HM,
                t1.taxa_Homem,
                t1.taxa_Mulher,
                t1.ano,
                t1.trimestre
            FROM
                taxa_desemprego t1
            LEFT JOIN mapeamento_geografico t2 ON t1.regiao = t2.nuts
            WHERE
                t1.regiao LIKE '%{filtro.strip()}%'
                OR t2.concelho LIKE '%{filtro.strip()}%'
                OR t2.nome_instituicao LIKE '%{filtro.strip()}%'
            GROUP BY t1.regiao, t1.ano, t1.trimestre
            ORDER BY t1.ano DESC, t1.trimestre DESC
            LIMIT 1;
        """
        return super()._run(sql)
    
class EscolaridadeRegionalTool(DadosSocioeconomicosTool):
    """
    Ferramenta para consultar o nível de escolaridade por região NUTS.
    Tabela: 'nivel_escolaridade'
    """

    name: str = "EscolaridadeRegionalTool"

    description: str = (
        "Útil para consultar o nível de escolaridade "
        "na tabela 'nivel_escolaridade'. Deve receber o nome da região. "
        "Retorna o valor em milhares de população por nível de escolaridade."
    )

    def _run(self, regiao: str) -> str:
        if regiao not in NUTS_II:
            regiao = resolve_nuts_from_city(regiao)
        sql = f"""
            SELECT 
                nuts_code, 
                regiao, 
                NE_Nenhum,
                NE_Básico_1_Ciclo,
                NE_Básico_2_Ciclo,
                NE_Básico_3_Ciclo,
                NE_Secundário,
                NE_Superior,
                trimestre
            FROM
                nivel_escolaridade
            WHERE
                regiao LIKE '%{regiao.strip()}%'
            ORDER BY ano DESC, trimestre DESC;
        """
        return super()._run(sql)
    

class RendimentoMedioRegionalTool(DadosSocioeconomicosTool):
    """
    Ferramenta para consultar o rendimento médio mensal por região NUTS.
    Tabela: 'rendimento_medio'
    """

    name: str = "RendimentoMedioRegionalTool"

    description: str = (
        "Útil para consultar o rendimento médio mensal "
        "na tabela 'rendimento_medio'. Deve receber a localização (pode ser o nome da cidade, de uma instituição, ou nome da região NUTS). "
        "Retorna o rendimento médio mensal."
    )

    def _run(self, localizacao: str) -> str:

        filtro = localizacao.strip()

        sql = f"""
            SELECT 
                t1.nuts_code, 
                t1.regiao, 
                t1.setor_1,
                t1.setor_2,
                t1.setor_3,
                t1.total,
                t1.ano,
                t1.trimestre
            FROM
                rendimento_medio t1
            LEFT JOIN mapeamento_geografico t2 ON t1.regiao = t2.nuts
            WHERE
                t1.regiao LIKE '%{filtro.strip()}%'
                OR t2.concelho LIKE '%{filtro.strip()}%'
                OR t2.nome_instituicao LIKE '%{filtro.strip()}%'
            GROUP BY t1.regiao, t1.ano, t1.trimestre
            ORDER BY t1.ano DESC, t1.trimestre DESC
            LIMIT 1;
        """
        return super()._run(sql)
    
class RendaM2Tool(DadosSocioeconomicosTool):
    """
    Ferramenta para verificar o valor médio das rendas por metro quadrado (m2).
    Tabela: 'rendas_por_m2'
    """ 
    name: str = "RendaM2Tool"
    description: str = (
        "Útil para consultar o valor médio das rendas por metro quadrado (m2) em euros. "
        "Deve receber a localização (pode ser o nome da cidade, de uma instituição, ou nome da região NUTS). "
        "Retorna o valor médio das rendas por m2 em euros."
    )

    def _run(self, localizacao: str) -> str:
        filtro = localizacao.strip()

        sql = f"""
            SELECT 
                t1.regiao, 
                t1.valor,
                t1.trimestre,
                t1.ano
            FROM 
                valor_rendas t1
            LEFT JOIN mapeamento_geografico t2 ON t1.regiao = t2.nuts
            WHERE 
                t1.regiao LIKE '%{filtro.strip()}%'
                OR t2.concelho LIKE '%{filtro.strip()}%'
                OR t2.nome_instituicao LIKE '%{filtro.strip()}%'
            GROUP BY t1.regiao, t1.ano, t1.trimestre
            ORDER BY t1.ano DESC, t1.trimestre DESC
            LIMIT 1;
        """

        return super()._run(sql)
    
class PerfilLaboralTool(DadosSocioeconomicosTool):
    """
    Ferramenta para criar e gerir o contexto laboral de um indivíduo.
    (cidade, area, salario)
    """

    name: str = "PerfilLaboralManager"
    description: str = (
        "Útil para armazenar o perfil laboral individual do utilizador (cidade, área de trabalho e salário) "
        "e usá-lo como contexto para comparações com as estatísticas regionais. "
        "Parâmetros: 'cidade' (str), 'area_trabalho' (str), 'salario_anual' (float)."
    )

    # Variáveis de estado (simulam uma sessão de utilizador)
    cidade: str = None
    area_trabalho: str = None
    salario_anual: float = None

    def _run(self, cidade: str = None, area_trabalho: str = None, salario_anual: float = None) -> str:
        if cidade is not None:
            self.cidade = cidade
            regiao = resolve_nuts_from_city(cidade)
        else:
            regiao = resolve_nuts_from_city(self.cidade) if self.cidade else "N/A"

        if area_trabalho is not None:
            self.area_trabalho = area_trabalho
        if salario_anual is not None:
            self.salario_anual = salario_anual
        
        output = "Contexto do Perfil Laboral Atualizado:\n"
        output += f"- Cidade/Região (NUTS): {self.cidade} / {regiao}\n"
        output += f"- Área de Trabalho: {self.area_trabalho}\n"
        output += f"- Salário Anual Estimado: {self.salario_anual if self.salario_anual is not None else 'N/A'} EUR"
            
        return output
    
# Lista de ferramentas disponíveis
socioeconomic_tools = [
    DesempregoRegionalTool(),
    EscolaridadeRegionalTool(),
    RendimentoMedioRegionalTool(),
    RendaM2Tool(),
    PerfilLaboralTool() 
]

