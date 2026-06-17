"""
PDF 文档生成引擎
从内容描述生成符合规范的 PDF 文档
"""

from .document_model import (
    Alignment, StandardFont, TextStyle, Point, Size, Rect,
    PageSize, PageMargins, TextRun, Paragraph, GraphicsObject,
    Rectangle, Line, LayoutTextLine, LayoutPage, Document
)
from .font_metrics import FontMetrics
from .layout_engine import LayoutEngine
from .pdf_writer import PdfWriter

__all__ = [
    'Alignment', 'StandardFont', 'TextStyle', 'Point', 'Size', 'Rect',
    'PageSize', 'PageMargins', 'TextRun', 'Paragraph', 'GraphicsObject',
    'Rectangle', 'Line', 'LayoutTextLine', 'LayoutPage', 'Document',
    'FontMetrics', 'LayoutEngine', 'PdfWriter'
]
__version__ = "1.0.0"
