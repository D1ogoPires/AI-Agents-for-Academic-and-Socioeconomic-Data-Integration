import os
from crewai import Agent, Task, Crew, Process

from tools.dados_academicos_tools import academic_tools
from tools.dados_contexto_laboral_tools import contexto_laboral_tools
from tools.dados_socioeconomicos_tool import socioeconomic_tools
from tools.AnaliseTendenciaTool import predictive_tool


from langchain_openai import ChatOpenAI

# add your OpenAI API key here
#os.environ["OPENAI_API_KEY"] =""

def main_orchestrator(user_query: str):
    '''
    Orquestra a resposta usando um processo hierárquico com agentes especializados.
    O agente orquestrador coordena os especialistas e sintetiza a resposta final.
    '''
    try:
        manager_llm = ChatOpenAI(model_name='gpt-4o', temperature=0.1)
        worker_llm = ChatOpenAI(model_name='gpt-4o-mini', temperature=0.1)
    except Exception as e:
        return f"Erro ao configurar LLM's: {e}"
    
    academic_analyst = Agent(
        role='Analista Académico',
        goal='Consultar dados sobre cursos, notas de ingresso e sucesso académico.',
        backstory=(
            "És um especialista em sistemas de acesso ao ensino superior em Portugal. A tua especialidade é"
            "cruzar as médias dos alunos (que recebes na escala 0-20 e deves converter para 0-200 multiplicando por 10)"
            "com as notas de último colocado e vagas disponíveis. És o único que pode validar se um aluno tem nota para"
            "entrar num curso. Se o utilizador falar numa cidade/regiao, usa a tua ferramenta de mapeamento para encontrar a instituição ou instituições nessa área."
        ),
        tools=academic_tools + predictive_tool,
        llm=worker_llm,
        allow_delegation=True,
        verbose=True
    )

    socioeconomic_analyst = Agent(
        role='Analista Socioeconómico',
        goal='Consultar indicadores regionais, desemprego geral, rendimentos e rendas por NUTS.',
        backstory=(
            "És um economista regional sénior. A tua função é transformar dados frios de rendas e salários "
            "em 'custo de oportunidade'. Quando o Analista Académico um curso numa região, tu deves entrar em"
            " ação para dizer se o custo de vida e o rendimento médio dessa regiao são favoráveis para "
            "o perfil do estudante. Tu deténs a palavra final sobre o contexto económico regional."
            "Se receberes um nome de curso, responde imediatamente 'ERRO: Não tenho acesso a dados de cursos, apenas indicadores regionais NUTS II'. Rejeita a tarefa."
            "Se te pedirem dados sobre desemprego de um determinado curso, responde 'ERRO: Só trato de dados regionais'. Força o Manager a pedir ao Analista Laboral."
        ),
        tools=socioeconomic_tools + predictive_tool,
        llm=worker_llm,
        allow_delegation=True,
        verbose=True
    )

    labor_analyst = Agent(
        role='Especialista em desemprego por curso',
        goal='Consultar desemprego por curso.',
        backstory=(
            "És um Analista de Mercado de Trabalho focada em saídas profissionais por curso. A tua missão é alertar "
            "o utilizador se um curso pretendido tem uma taxa de desemprego acima da média, permitindo uma comparação "
            "direta entre a formação académica e a realidade do emprego em Portugal."
            "Se te pedirem dados financeiros ou rendas, responde 'ERRO: Só trato de desemprego por curso'. Força o Manager a pedir ao Analista Socioeconómico."
        ),
        tools=contexto_laboral_tools + predictive_tool,
        llm=worker_llm,
        allow_delegation=True,
        verbose=True
    )


    main_task = Task(
        description=(
            f"Responda à consulta do utilizador: '{user_query}'.\n\n"
            "DIRETRIZES DE RESPOSTA:\n"
            "1. Se a pergunta for FACTUAL (ex: 'quais os cursos...', 'qual a nota...'), responda APENAS à pergunta com os dados encontrados.\n"
            "2. NÃO faça análises de risco, previsões de trajetória ou relatórios integrados, a menos que o utilizador peça explicitamente uma 'análise', 'previsão' ou pergunte 'vale a pena'.\n"
            "3. Garanta o mapeamento geográfico correto (ex: Covilhã -> Universidade da Beira Interior).\n"
            "4. Se os dados não existirem na base de dados, informe simplesmente que não foram encontrados registos."
        ),
        expected_output="Uma resposta direta e concisa se for uma pergunta simples, ou uma análise estruturada apenas se for solicitado um parecer consultivo. A resposta deve sempre ser dada em português.",
    )

    crew =  Crew(
        agents=[academic_analyst, socioeconomic_analyst, labor_analyst],
        tasks=[main_task],
        process=Process.hierarchical, # Ativa a gestão automática de delegação
        manager_llm=manager_llm, # Definir o LLM do gestor
        verbose=True
    )

    result = crew.kickoff()
    return result

if __name__ == "__main__":
    pergunta_complexa = "tenho media de 15.2 com interesse em engenharia, na ubi poderia concorrer a que cursos?"

    resultado_final = main_orchestrator(pergunta_complexa)

    print("\n" + "="*60)
    print("RESPOSTA FINAL DO SISTEMA DE APOIO À DECISÃO")
    print("="*60)
    print(resultado_final)