import os
from crewai import Agent, Task, Crew, Process
from tools.dados_academicos_tools import academic_tools


def create_academic_agent_crew(user_query: str):
    '''
    Cria e executa a Crew do Agente Académico
    '''

    # Definição do Agente Académico
    # Este agente é o especialista que sabe como usar as ferramentas académicas
    academic_analyst = Agent(
        role='Analista Académico e Especialista em Estatísticas de Ensino Superior',
        goal='Fornecer informações precisas sobre cursos, notas e taxas de sucesso, analisando dados de diplomados, colocados e percursos.',
        backstory=(
            "É um perito em estatísticas da DGES e DGEEC. A sua especialidade é interpretar "
            "dados de ingresso e conclusão. Tem acesso direto à base de dados de cursos, "
            "notas de corte, vagas e taxas de sucesso/abandono. Deve usar as suas ferramentas "
            "de consulta SQL para responder a todas as questões de forma factual."
        ),
        tools=academic_tools, # Atribui as ferramentas SQL
        verbose=True, # Mostrar o raciocínio do agente
        allow_delegation=False, # Não delega a outros agentes
    )

    # Definição da Tarefa
    analysis_task = Task(
        description=f"Analise os dados académicos disponíveis para responder à seguinte questão do utilizador: '{user_query}'. Deve usar as ferramentas de consulta de base de dados para recolher a informação necessária (Notas, Taxa de Conclusão ou Top Diplomados) e sintetizar a resposta de forma clara.",
        agent=academic_analyst,
        expected_output="Uma resposta clara e concisa, baseada em dados factuais da base de dados, citando os números de nota, vagas e/ou taxas de conclusão/sucesso relevantes para a questão."
    )

    academic_crew = Crew(
        agents=[academic_analyst],
        tasks=[analysis_task],
        process=Process.sequential,
        verbose=2
    )

    #Execução da Crew
    print(" A iniciar a análise do Agente Académico...")
    result = academic_crew.kickoff()
    return result

if __name__ == "__main__":

    
    pergunta_do_utilizador = "Quais são as 3 notas mais altas para cursos de Engenharia Informática em Lisboa e qual a taxa de sucesso desses cursos?"
    pergunta_do_utilizador2 = "Tenho média de 10,9, entro em Engenharia Informática na Universidade da Beira Interior?"

    final_report = create_academic_agent_crew(pergunta_do_utilizador2)

    print("\n\n===========================================")
    print("    Resposta Final do Agente Académico")
    print("===========================================")
    print(final_report)