from langchain_core.prompts import ChatPromptTemplate
from app.infrastructure.llm.ollama_client import get_chat_llm


llm = get_chat_llm(temperature=0.0)

def build_rag_chain():
    prompt = ChatPromptTemplate.from_messages([
        ("system", "{system_prompt}"),
        ("human", """Retrieved Context:
                    ----------------
                    {context}   

                    User Question:
                    --------------
                    {question}

                    Provide your answer strictly following the system instructions:""")
            ])
    
    chain = prompt | llm
    return chain
