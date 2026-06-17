"""
PDF 生成引擎 - 文档对象模型模块
定义页面、文本、图形等核心对象的数据结构
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import Enum


class Alignment(Enum):
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"
    JUSTIFY = "justify"


class StandardFont(Enum):
    TIMES_ROMAN = "Times-Roman"
    TIMES_BOLD = "Times-Bold"
    TIMES_ITALIC = "Times-Italic"
    TIMES_BOLD_ITALIC = "Times-BoldItalic"
    HELVETICA = "Helvetica"
    HELVETICA_BOLD = "Helvetica-Bold"
    HELVETICA_OBLIQUE = "Helvetica-Oblique"
    HELVETICA_BOLD_OBLIQUE = "Helvetica-BoldOblique"
    COURIER = "Courier"
    COURIER_BOLD = "Courier-Bold"
    COURIER_OBLIQUE = "Courier-Oblique"
    COURIER_BOLD_OBLIQUE = "Courier-BoldOblique"
    SYMBOL = "Symbol"
    ZAPF_DINGBATS = "ZapfDingbats"


@dataclass
class TextStyle:
    font: StandardFont = StandardFont.HELVETICA
    size: float = 12.0
    color: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    leading: Optional[float] = None

    @property
    def line_height(self) -> float:
        return self.leading if self.leading is not None else self.size * 1.2


@dataclass
class Point:
    x: float
    y: float


@dataclass
class Size:
    width: float
    height: float


@dataclass
class Rect:
    x: float
    y: float
    width: float
    height: float

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def top(self) -> float:
        return self.y + self.height

    @property
    def bottom(self) -> float:
        return self.y


class PageSize:
    A4 = Size(595.28, 841.89)
    LETTER = Size(612.0, 792.0)
    LEGAL = Size(612.0, 1008.0)
    A3 = Size(841.89, 1190.55)


@dataclass
class PageMargins:
    left: float = 72.0
    right: float = 72.0
    top: float = 72.0
    bottom: float = 72.0


@dataclass
class TextRun:
    text: str
    style: TextStyle = field(default_factory=TextStyle)


@dataclass
class Paragraph:
    runs: List[TextRun] = field(default_factory=list)
    alignment: Alignment = Alignment.LEFT
    space_before: float = 0.0
    space_after: float = 0.0
    indent: float = 0.0

    @classmethod
    def simple(cls, text: str, style: Optional[TextStyle] = None,
               alignment: Alignment = Alignment.LEFT,
               space_before: float = 0.0, space_after: float = 6.0) -> 'Paragraph':
        style = style or TextStyle()
        return cls(
            runs=[TextRun(text=text, style=style)],
            alignment=alignment,
            space_before=space_before,
            space_after=space_after
        )


@dataclass
class GraphicsObject:
    pass


@dataclass
class Rectangle(GraphicsObject):
    x: float
    y: float
    width: float
    height: float
    stroke_color: Optional[Tuple[float, float, float]] = (0.0, 0.0, 0.0)
    fill_color: Optional[Tuple[float, float, float]] = None
    line_width: float = 1.0


@dataclass
class Line(GraphicsObject):
    x1: float
    y1: float
    x2: float
    y2: float
    color: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    line_width: float = 1.0


@dataclass
class LayoutTextLine:
    x: float
    y: float
    width: float
    height: float
    runs: List[TextRun] = field(default_factory=list)


@dataclass
class LayoutPage:
    page_number: int
    size: Size
    margins: PageMargins
    content_area: Rect
    text_lines: List[LayoutTextLine] = field(default_factory=list)
    graphics: List[GraphicsObject] = field(default_factory=list)


@dataclass
class Document:
    pages: List[LayoutPage] = field(default_factory=list)
    content: List = field(default_factory=list)
    default_page_size: Size = field(default_factory=lambda: PageSize.A4)
    default_margins: PageMargins = field(default_factory=PageMargins)
    default_style: TextStyle = field(default_factory=TextStyle)

    def add_paragraph(self, text: str, style: Optional[TextStyle] = None,
                      alignment: Alignment = Alignment.LEFT,
                      space_before: float = 0.0, space_after: float = 6.0) -> 'Document':
        self.content.append(Paragraph.simple(text, style, alignment, space_before, space_after))
        return self

    def add_graphics(self, graphic: GraphicsObject) -> 'Document':
        self.content.append(graphic)
        return self
