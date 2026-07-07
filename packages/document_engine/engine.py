import httpx
import os
import io
from typing import Optional

class DocumentEngine:
    """
    Online Service Ready Document Engine.
    Uses Gotenberg (Docker-based Open Source API) instead of local binaries.
    """
    def __init__(self, gotenberg_url: str = "http://localhost:3000"):
        self.gotenberg_url = gotenberg_url

    async def json_to_docx(self, structured_data: dict, output_path: str):
        """Structured JSON 데이터를 기반으로 전문적인 DOCX 파일을 생성합니다."""
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement

        doc = Document()
        
        # 기본 폰트 설정 (한글 대응)
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Malgun Gothic'
        font.size = Pt(10)
        style._element.rPr.rFonts.set(qn('w:eastAsia'), 'Malgun Gothic')

        # 제목 (Title)
        title_pg = doc.add_paragraph()
        title_pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title_pg.add_run(structured_data.get('title', '문서'))
        run.font.size = Pt(24)
        run.font.bold = True
        doc.add_paragraph() # 여백

        # 요소별 렌더링
        for el in structured_data.get('elements', []):
            el_type = el.get('type')
            
            if el_type == 'paragraph':
                p = doc.add_paragraph(el.get('text', ''))
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            
            elif el_type == 'article':
                # 조항 헤더
                p = doc.add_paragraph()
                p.margin_top = Pt(12)
                run = p.add_run(f"제 {el.get('number')} 조 ({el.get('title')})")
                run.font.bold = True
                run.font.size = Pt(12)
                # 조항 본문
                doc.add_paragraph(el.get('content', ''))
            
            elif el_type == 'table':
                headers = el.get('headers', [])
                rows = el.get('rows', [])
                table = doc.add_table(rows=1, cols=len(headers))
                table.style = 'Table Grid'
                
                # 헤더 설정
                hdr_cells = table.rows[0].cells
                for i, h in enumerate(headers):
                    hdr_cells[i].text = h
                    hdr_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    # 배경색 설정 (XML 직접 조작)
                    shading_elm = OxmlElement('w:shd')
                    shading_elm.set(qn('w:fill'), 'F2F2F2')
                    hdr_cells[i]._element.get_or_add_tcPr().append(shading_elm)

                # 데이터 행
                for row_data in rows:
                    row_cells = table.add_row().cells
                    for i, cell_val in enumerate(row_data):
                        row_cells[i].text = str(cell_val)

            elif el_type == 'signature_grid':
                doc.add_paragraph() # 여백
                table = doc.add_table(rows=1, cols=len(el.get('parties', [])))
                row_cells = table.rows[0].cells
                for i, party in enumerate(el.get('parties', [])):
                    p = row_cells[i].paragraphs[0]
                    p.add_run(f"{party.get('label')}\n\n").bold = True
                    p.add_run(f"성명: {party.get('name')}\n")
                    p.add_run("(인/서명)").font.size = Pt(8)
                    row_cells[i].width = Pt(200)

            elif el_type == 'horizontal_line':
                doc.add_paragraph("________________________________________________")

        doc.save(output_path)
        return True

    async def markdown_to_pdf(self, md_content: str, output_path: str):
        """Markdown을 HTML로 변환 후 Gotenberg Chromium 엔진으로 PDF를 생성합니다."""
        import markdown
        # 혹시 모를 코드 블록 태그 제거
        clean_md = md_content.replace('```markdown', '').replace('```', '').strip()
        html_content = markdown.markdown(clean_md, extensions=['tables', 'fenced_code', 'toc'])
        
        # 전문적인 한국 공식 문서용 CSS 추가 (명조체 중심)
        full_html = f"""
        <html>
            <head>
                <meta charset="utf-8">
                <style>
                    @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;700&display=swap');
                    
                    body {{ 
                        font-family: 'Noto Serif KR', 'Batang', 'AppleMyungjo', serif; 
                        line-height: 1.8; 
                        color: #111;
                        max-width: 900px;
                        margin: 0 auto;
                        padding: 60px 80px;
                        background: white;
                    }}
                    h1 {{ text-align: center; font-size: 2.5em; margin-bottom: 50px; border-bottom: 3px double #000; padding-bottom: 20px; }}
                    h2 {{ font-size: 1.5em; margin-top: 40px; border-bottom: 1px solid #ddd; padding-bottom: 10px; }}
                    h3 {{ font-size: 1.2em; margin-top: 30px; color: #333; }}
                    p {{ margin: 15px 0; text-align: justify; }}
                    
                    table {{ border-collapse: collapse; width: 100%; margin: 25px 0; border: 1.5px solid #000; }}
                    th, td {{ border: 1px solid #aaa; padding: 12px; text-align: left; font-size: 0.95em; }}
                    th {{ background-color: #f2f2f2; font-weight: bold; text-align: center; width: 25%; }}
                    
                    blockquote {{ border-left: 5px solid #eee; padding-left: 20px; margin: 20px 0; color: #555; }}
                    hr {{ border: 0; border-top: 1px solid #eee; margin: 40px 0; }}
                    
                    .center {{ text-align: center; }}
                    
                    @media print {{
                        body {{ padding: 0; }}
                        @page {{ margin: 2cm; }}
                    }}
                </style>
            </head>
            <body>{html_content}</body>
        </html>
        """
        
        async with httpx.AsyncClient() as client:
            files = {
                'index.html': ('index.html', full_html, 'text/html')
            }
            url = os.getenv("GOTENBERG_URL", self.gotenberg_url)
            response = await client.post(
                f"{url}/forms/chromium/convert/html",
                files=files,
                timeout=30.0
            )
            
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                return True
            else:
                raise Exception(f"Gotenberg Chromium Error: {response.text}")

    async def markdown_to_docx(self, md_content: str, output_path: str):
        """DOCX 변환은 LibreOffice 엔진을 사용하기 위해 먼저 HTML로 변환합니다."""
        import markdown
        # 혹시 모를 코드 블록 태그 제거
        clean_md = md_content.replace('```markdown', '').replace('```', '').strip()
        html_content = markdown.markdown(clean_md)
        async with httpx.AsyncClient() as client:
            files = {
                'file.html': ('file.html', html_content, 'text/html')
            }
            url = os.getenv("GOTENBERG_URL", self.gotenberg_url)
            response = await client.post(
                f"{url}/forms/libreoffice/convert",
                files=files,
                timeout=30.0
            )
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                return True
            else:
                raise Exception(f"Gotenberg LibreOffice Error: {response.text}")

    async def docx_to_pdf(self, docx_path: str, output_path: str):
        """DOCX를 PDF로 변환합니다. (Gotenberg LibreOffice 필터 활용)"""
        # Ensure we use the URL from environment if available
        url = os.getenv("GOTENBERG_URL", self.gotenberg_url)
        async with httpx.AsyncClient() as client:
            with open(docx_path, 'rb') as f:
                files = {
                    'file.docx': ('file.docx', f, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
                }
                url = os.getenv("GOTENBERG_URL", self.gotenberg_url)
                response = await client.post(
                    f"{url}/forms/libreoffice/convert",
                    files=files,
                    timeout=30.0
                )
            
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                return True
            else:
                raise Exception(f"Gotenberg DOCX to PDF Error: {response.text}")

    async def docx_to_hwpx(self, docx_path: str, output_path: str):
        """
        pypandoc_hwpx를 사용하여 DOCX를 진짜 HWPX(XML/ZIP) 포맷으로 변환합니다.
        """
        try:
            import pypandoc_hwpx
            from pypandoc_hwpx.PandocToHwpx import PandocToHwpx
            
            # 기본 reference-doc 경로 찾기
            pkg_dir = os.path.dirname(pypandoc_hwpx.__file__)
            default_ref = os.path.join(pkg_dir, "blank.hwpx")
            
            # 진짜 변환 수행
            PandocToHwpx.convert_to_hwpx(docx_path, output_path, default_ref)
            
            # 바이너리 검증: HWPX는 ZIP 기반이므로 'PK'로 시작해야 합니다.
            if os.path.exists(output_path):
                with open(output_path, "rb") as f:
                    header = f.read(2)
                    if header == b"PK":
                        return True
            return False
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"HWPX Conversion Error: {str(e)}")
            return False
