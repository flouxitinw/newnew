import io
import pdfplumber
from docx import Document


class DocumentParser:
    """文档解析器（支持 PDF 和 DOCX）"""

    @staticmethod
    def parse_pdf(file_bytes: bytes) -> str:
        """解析 PDF 文件"""
        text = ""
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()

    @staticmethod
    def parse_docx(file_bytes: bytes) -> str:
        """解析 DOCX 文件"""
        doc = Document(io.BytesIO(file_bytes))
        text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
        return text.strip()

    @staticmethod
    def parse_file(file_bytes: bytes, file_type: str) -> str:
        """统一解析接口"""
        if file_type.lower() == "pdf":
            return DocumentParser.parse_pdf(file_bytes)
        elif file_type.lower() in ["docx", "doc"]:
            return DocumentParser.parse_docx(file_bytes)
        else:
            raise ValueError(f"不支持的文件类型: {file_type}")


# 全局实例
document_parser = DocumentParser()
