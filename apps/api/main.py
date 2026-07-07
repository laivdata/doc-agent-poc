import os
import sys
import uuid
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

# 프로젝트 루트 추가
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from apps.api.agent import get_agent
from packages.document_engine.engine import DocumentEngine

load_dotenv()

app = FastAPI(title="Doc-Agent-POC API (Online Service Ready)")

# Gotenberg URL 설정 (환경 변수 우선)
GOTENBERG_URL = os.getenv("GOTENBERG_URL", "http://localhost:3000")
engine = DocumentEngine(gotenberg_url=GOTENBERG_URL)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    messages: List[dict]

class GenerateRequest(BaseModel):
    content: str
    format: str

@app.get("/")
async def root():
    return {"message": "Online Doc-Agent API is running", "engine_url": GOTENBERG_URL}

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        agent = get_agent()
        response_content = await agent.get_response(request.messages)
        return {"role": "assistant", "content": response_content}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate")
async def generate_document(request: GenerateRequest):
    temp_dir = "temp_docs"
    os.makedirs(temp_dir, exist_ok=True)
    
    file_id = str(uuid.uuid4())
    
    try:
        import json
        is_json = False
        structured_data = None
        try:
            # ```json ... ``` 블록 제거 후 파싱 시도
            json_str = request.content.replace('```json', '').replace('```', '').strip()
            structured_data = json.loads(json_str)
            is_json = True
        except:
            is_json = False

        if is_json and structured_data:
            # V7: Structured JSON -> DOCX -> PDF/HWPX (The Pivot Strategy)
            docx_path = os.path.join(temp_dir, f"{file_id}.docx")
            await engine.json_to_docx(structured_data, docx_path)
            
            if request.format == "pdf":
                pdf_path = os.path.join(temp_dir, f"{file_id}.pdf")
                await engine.docx_to_pdf(docx_path, pdf_path)
                final_path = pdf_path
            elif request.format == "hwpx":
                hwpx_path = os.path.join(temp_dir, f"{file_id}.hwpx")
                await engine.docx_to_hwpx(docx_path, hwpx_path)
                final_path = hwpx_path
            else:
                final_path = docx_path
        else:
            # 기존 Markdown 경로 (폴백)
            if request.format == "pdf":
                pdf_path = os.path.join(temp_dir, f"{file_id}.pdf")
                # 여기서도 더 나은 품질을 위해 MD -> HTML -> PDF 대신 MD -> DOCX -> PDF 고려 가능
                await engine.markdown_to_pdf(request.content, pdf_path)
                final_path = pdf_path
            else:
                docx_path = os.path.join(temp_dir, f"{file_id}.docx")
                await engine.markdown_to_docx(request.content, docx_path)
                final_path = docx_path
                
                if request.format == "hwpx":
                    hwpx_path = os.path.join(temp_dir, f"{file_id}.hwpx")
                    with open(docx_path, "rb") as f:
                        await engine.docx_to_hwpx(f.read(), hwpx_path)
                    final_path = hwpx_path
            
        return {"status": "success", "file_id": file_id, "format": request.format}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Generation Error: {str(e)}")

@app.get("/download/{file_id}")
async def download_file(file_id: str):
    # 신규 통합 엔드포인트
    target_dir = "temp_docs"
    for ext in ["pdf", "hwpx", "docx"]:
        file_path = os.path.join(target_dir, f"{file_id}.{ext}")
        if os.path.exists(file_path):
            return FileResponse(file_path, filename=f"{file_id}.{ext}")
    raise HTTPException(status_code=404, detail="File not found")

@app.get("/download/{format}/{file_id}")
async def download_file_legacy(format: str, file_id: str):
    # 레거시 경로 지원
    target_dir = "temp_docs"
    file_path = os.path.join(target_dir, f"{file_id}.{format}")
    if os.path.exists(file_path):
        return FileResponse(file_path, filename=f"{file_id}.{format}")
    
    return await download_file(file_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
