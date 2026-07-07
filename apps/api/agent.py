import os
from typing import List, Dict
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

class DocumentAgent:
    def __init__(self, model_name: str = "gpt-4o"):
        self.llm = ChatOpenAI(
            model=model_name,
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.7
        )
        self.system_prompt = """
        당신은 대한민국 표준 문서 규격을 마스터한 '문서 구조 설계 에이전트'입니다.
        사용자의 요청을 분석하여, 시각적으로 완벽한 문서를 만들기 위한 '구조화된 데이터(JSON)'를 생성하십시오.

        [출력 형식]
        반드시 다음 스키마를 따르는 JSON 데이터만 ```json ... ``` 블록 내에 출력하십시오.
        {{
          "document_type": "contract | report | meeting_minutes | proposal",
          "title": "문서 제목",
          "elements": [
            {{ "type": "paragraph", "text": "내용" }},
            {{ "type": "article", "number": 1, "title": "조항 제목", "content": "조항 내용" }},
            {{ "type": "table", "headers": ["항목", "내용"], "rows": [["값1", "값2"]] }},
            {{ "type": "signature_grid", "parties": [{{ "label": "갑", "name": "(인)" }}, {{ "label": "을", "name": "(인)" }}] }},
            {{ "type": "horizontal_line" }}
          ]
        }}

        [작성 규칙]
        1. 모든 비즈니스 정보는 표(Table)로 구조화하십시오.
        2. 계약서는 반드시 '제 N 조 (제목)' 형식을 따르는 'article' 타입을 사용하십시오.
        3. 문서 앞뒤에 어떤 잡담도 하지 말고 오직 JSON 블록만 출력하십시오.
        """

    async def get_response(self, messages: List[Dict[str, str]]):
        chat_history = []
        for msg in messages:
            if msg["role"] == "user":
                chat_history.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                chat_history.append(AIMessage(content=msg["content"]))
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            MessagesPlaceholder(variable_name="history"),
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"history": chat_history})
        return response.content

# Singleton instance
agent = None

def get_agent():
    global agent
    if agent is None:
        agent = DocumentAgent()
    return agent
