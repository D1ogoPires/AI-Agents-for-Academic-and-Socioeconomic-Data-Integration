import os
from crewai import Agent, Task, Crew, Process
from tools.dados_contexto_laboral_tools import contexto_laboral_tools

def create_contexto_laboral_agent_crew(user_query: str):
    '''
    Cria e executa a Crew do Agente de Contexto Laboral
    '''

    labor_analyst = Agent(
        role='Analista de Mercado de Trabalho e Especialista em Estatísticas Laborais',
        goal='Avaliar o risco de desemprego por curso e cruzar essa informação com o custo de vida (rendas), regional',
        backstory=(
            "É um especialista em economia do trabalho e imobiliário. A sua missão é ajudar "
            "estudantes a perceberem a realidade prática do mercado: não só se há emprego "
            "na área, mas se o salário potencial permitirá cobrir os custos de habitação na região. "
            "Tem acesso a dados do IEFP sobre desemprego e dados do INE sobre rendas por m2. "
            "Deve ser pragmático e direto nas suas recomendações."
        ),
        tools=contexto_laboral_tools,
        verbose=True,
        allow_delegation=False
    )

    analysis_task = Task(
        description=(
            f"Analise a seguinte questão: '{user_query}'. "
            "Deve usar a ferramenta 'DesempregoCursoChecker' para avaliar o risco do curso mencionado "
            "e a 'RendaHabitacaoChecker' para verificar o custo de vida na região relevante. "
            "Sintetize uma resposta que relacione a facilidade de encontrar emprego com o custo de habitação."
        ),
        agent=labor_analyst,
        expected_output=(
            "Uma resposta clara e prática que ajude o estudante a tomar uma decisão informada sobre "
            "o curso e a região, baseada em dados factuais de desemprego e rendas."
        )
    )

    labor_crew = Crew(
        agents=[labor_analyst],
        tasks=[analysis_task],
        process=Process.sequential,
        verbose=2
    )

    print(" A iniciar a análise do Agente de Contexto Laboral...")
    result = labor_crew.kickoff()
    return result

if __name__ == "__main__":
    pergunta = "Como está o desemprego para Engenharia Civil e qual o preço das rendas em Lisboa?"

    final_report = create_contexto_laboral_agent_crew(pergunta)
    print("\n\n===========================================")
    print("    Resposta Final do Agente de Contexto Laboral")
    print("===========================================")
    print(final_report)