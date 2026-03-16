import os
from crewai import Agent, Task, Crew, Process
from tools.dados_socioeconomicos_tool import socioeconomic_tools

def create_socioeconomic_agent_crew(user_query: str):
    '''
    Cria e executa a Crew do Agente Socioeconómico
    '''

    # Definição do Agente Socioeconómico
    socioeconomic_analyst = Agent(
        role='Analista Socioeconómico e Especialista em Estatísticas Regionais',
        goal='Fornecer informações precisas sobre indicadores socioeconómicos, analisando dados de emprego, educação e demografia por região NUTS.',
        backstory=(
            "É um perito em estatísticas regionais de Portugal. A sua missão é traduzir "
            "dados de rendimento, desemprego e escolaridade em conclusões concretas "
            "sobre o potencial de emprego em diferentes áreas do país. Trabalha para fornecer "
            "o contexto laboral. Deve usar todas as suas ferramentas para responder."
        ),
        tools=socioeconomic_tools,
        verbose=True, 
        allow_delegation=False
    )

    analasis_task = Task(
        description=f"Realize uma análise socioeconómica completa para a região mencionada na seguinte questão: '{user_query}'."
         "Use as ferramentas de consulta para buscar a taxa de desemprego, o rendimento médio por setor e a distribuição do nível de escolaridade."
          " Sintetize os dados para descrever o perfil de risco e oportunidade da região.",
        agent=socioeconomic_analyst,
        expected_output="Um relatório conciso que descreve o perfil da região, contendo: a taxa de desemprego total (HM),"
         "o setor com maior rendimento médio, e o nível de escolaridade mais comum (em milhares) da população ativa."
    )

    socioeconomic_crew = Crew(
        agents=[socioeconomic_analyst],
        tasks=[analasis_task],
        process=Process.sequential,
        verbose=2
    )

    print(" A iniciar a análise do Agente Socioeconômico...")
    result = socioeconomic_crew.kickoff()
    return result

if __name__ == "__main__":
    pergunta_do_utilizador = "Descreva a situação do mercado de trabalho na região do Norte. Qual o rendimento médio do setor terciário e a taxa de desemprego no sexo masculino?"
    
    final_report = create_socioeconomic_agent_crew(pergunta_do_utilizador)
    
    print("\n\n===========================================")
    print("    Resposta Final do Agente Socioeconómico")
    print("===========================================")
    print(final_report)