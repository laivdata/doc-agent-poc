import os
import pytest
import asyncio
from packages.document_engine.engine import DocumentEngine

@pytest.fixture
def engine():
    return DocumentEngine()

@pytest.fixture
def temp_dir():
    path = "tests/temp"
    os.makedirs(path, exist_ok=True)
    yield path
    # Cleanup after tests
    for f in os.listdir(path):
        os.remove(os.path.join(path, f))
    os.rmdir(path)

@pytest.mark.asyncio
async def test_json_to_docx_creation(engine, temp_dir):
    docx_path = os.path.join(temp_dir, "test.docx")
    data = {
        "title": "Unit Test Document",
        "elements": [{"type": "paragraph", "text": "Hello World"}]
    }
    success = await engine.json_to_docx(data, docx_path)
    assert success is True
    assert os.path.exists(docx_path)
    # Check DOCX magic number (PK)
    with open(docx_path, "rb") as f:
        header = f.read(4)
        assert header == b"PK\x03\x04"

@pytest.mark.asyncio
async def test_docx_to_pdf_magic_number(engine, temp_dir):
    docx_path = os.path.join(temp_dir, "input.docx")
    pdf_path = os.path.join(temp_dir, "output.pdf")
    
    # Create a dummy docx first
    data = {"title": "PDF Test", "elements": []}
    await engine.json_to_docx(data, docx_path)
    
    success = await engine.docx_to_pdf(docx_path, pdf_path)
    assert success is True
    assert os.path.exists(pdf_path)
    
    # Check PDF magic number (%PDF)
    with open(pdf_path, "rb") as f:
        header = f.read(4)
        assert header == b"%PDF"

@pytest.mark.asyncio
async def test_docx_to_hwpx_integrity(engine, temp_dir):
    docx_path = os.path.join(temp_dir, "input_hwpx.docx")
    hwpx_path = os.path.join(temp_dir, "output.hwpx")
    
    # Create a dummy docx first
    data = {"title": "HWPX Test", "elements": []}
    await engine.json_to_docx(data, docx_path)
    
    # Currently, this will pass because I modified docx_to_hwpx to write a text message,
    # but the REAL test should expect PK header.
    # For now, let's mark it as a failing check for PK header to prove our point.
    success = await engine.docx_to_hwpx(docx_path, hwpx_path)
    
    # This will FAIL if it's the old fake PDF or the current text message.
    # It MUST be PK header for a real HWPX.
    with open(hwpx_path, "rb") as f:
        header = f.read(4)
        # Real HWPX is a ZIP file
        assert header == b"PK\x03\x04", "HWPX must be a valid ZIP/XML based file (starting with PK)"
