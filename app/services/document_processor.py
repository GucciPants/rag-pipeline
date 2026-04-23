import io
import re
from typing import Optional
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from bs4 import BeautifulSoup

from app.config import settings


class DocumentProcessor:
    def __init__(self):
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
    
    def extract_text(self, file_content: bytes, filename: str) -> str:
        ext = Path(filename).suffix.lower()
        
        if ext == ".pdf":
            return self._extract_pdf(file_content)
        elif ext == ".docx":
            return self._extract_docx(file_content)
        elif ext == ".doc":
            return self._extract_doc(file_content)
        elif ext == ".html":
            return self._extract_html(file_content)
        else:
            return file_content.decode("utf-8", errors="ignore")
    
    def _extract_doc(self, content: bytes) -> str:
        import subprocess
        import tempfile
        import os
        
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.doc') as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            
            result = subprocess.run(
                ['antiword', '-w', '0', tmp_path],
                capture_output=True, text=True, timeout=30
            )
            os.unlink(tmp_path)
            
            if result.returncode == 0 and result.stdout:
                return result.stdout
            else:
                print(f"antiword error: {result.stderr}")
                return content.decode("utf-8", errors="ignore")
        except FileNotFoundError:
            print("antiword not installed")
            return content.decode("utf-8", errors="ignore")
        except Exception as e:
            print(f"DOC extraction error: {e}")
            return content.decode("utf-8", errors="ignore")
    
    def _extract_pdf(self, content: bytes) -> str:
        try:
            reader = PdfReader(io.BytesIO(content))
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text if text else ""
        except Exception as e:
            print(f"PDF extraction error: {e}")
            return content.decode("utf-8", errors="ignore")
    
    def _extract_docx(self, content: bytes) -> str:
        try:
            doc = Document(io.BytesIO(content))
            text = ""
            for para in doc.paragraphs:
                text += para.text + "\n"
            return text if text else ""
        except Exception as e:
            print(f"DOCX extraction error: {e}")
            return content.decode("utf-8", errors="ignore")
    
    def _extract_html(self, content: bytes) -> str:
        soup = BeautifulSoup(content, "lxml")
        return soup.get_text(separator="\n", strip=True)
    
    def chunk_text(self, text: str) -> list[str]:
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n+', '\n', text)
        
        if len(text) <= self.chunk_size:
            return [text] if text.strip() else []
        
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + self.chunk_size
            
            if end < text_len:
                last_newline = text.rfind('\n', start, end)
                last_period = text.rfind('. ', start, end)
                
                if last_newline > start + self.chunk_size // 2:
                    end = last_newline
                elif last_period > start + self.chunk_size // 2:
                    end = last_period + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - self.chunk_overlap
            if start >= text_len:
                break
        
        return chunks


document_processor = DocumentProcessor()