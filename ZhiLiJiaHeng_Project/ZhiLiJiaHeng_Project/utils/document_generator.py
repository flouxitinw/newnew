import io
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT


class DocumentGenerator:
    """法律文书生成器（Word 格式）"""

    def generate_legal_document(self, content: str, title: str = "法律文书") -> bytes:
        """
        生成 Word 格式的法律文书

        参数：
        - content: 文书内容（Markdown 或纯文本）
        - title: 文书标题

        返回：Word 文件的字节流
        """

        doc = Document()

        # 设置标题
        title_para = doc.add_paragraph(title)
        title_para.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        title_run = title_para.runs[0]
        title_run.font.size = Pt(18)
        title_run.font.bold = True
        title_run.font.name = "宋体"

        doc.add_paragraph()  # 空行

        # 添加正文内容（分段处理）
        for line in content.split("\n"):
            if line.strip():
                para = doc.add_paragraph(line)
                para_run = para.runs[0]
                para_run.font.size = Pt(12)
                para_run.font.name = "宋体"

        # 添加页脚
        section = doc.sections[0]
        footer = section.footer
        footer_para = footer.paragraphs[0]
        footer_para.text = "本文档由小律同学 AI 助手生成"
        footer_para.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        footer_run = footer_para.runs[0]
        footer_run.font.size = Pt(9)
        footer_run.font.color.rgb = RGBColor(128, 128, 128)

        # 保存到字节流
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)

        return file_stream.getvalue()


# 全局实例
document_generator = DocumentGenerator()
