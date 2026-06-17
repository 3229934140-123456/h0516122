"""
PDF 生成引擎 - PDF 序列化模块
负责将排版好的文档输出为符合 PDF 规范的文件:
- PDF 对象系统(字典、数组、字符串、数字、引用)
- 间接对象管理
- 交叉引用表(xref)
- 页面树结构(Pages / Page)
- 内容流生成(文本绘制、图形操作)
- PDF 文件头、尾部、trailer
"""

import io
import os
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass

from .document_model import (
    LayoutPage, LayoutTextLine, Paragraph, TextRun,
    GraphicsObject, Rectangle, Line, Alignment, StandardFont,
    TextStyle
)
from .font_metrics import FontMetrics


class PdfObject:
    """PDF 对象基类"""
    def to_bytes(self) -> bytes:
        raise NotImplementedError


class PdfNull(PdfObject):
    def to_bytes(self) -> bytes:
        return b'null'


class PdfBoolean(PdfObject):
    def __init__(self, value: bool):
        self.value = value

    def to_bytes(self) -> bytes:
        return b'true' if self.value else b'false'


class PdfNumber(PdfObject):
    def __init__(self, value):
        self.value = value

    def to_bytes(self) -> bytes:
        if isinstance(self.value, int):
            return str(self.value).encode('ascii')
        else:
            formatted = f"{self.value:.5f}".rstrip('0').rstrip('.')
            if formatted == '' or formatted == '-':
                formatted = '0'
            return formatted.encode('ascii')


class PdfString(PdfObject):
    def __init__(self, value: bytes):
        self.value = value

    @classmethod
    def from_text(cls, text: str) -> 'PdfString':
        return cls(FontMetrics.to_pdf_encoding(text))

    def to_bytes(self) -> bytes:
        escaped = bytearray()
        escaped.append(ord('('))
        for b in self.value:
            if b == ord('('):
                escaped.extend(b'\\(')
            elif b == ord(')'):
                escaped.extend(b'\\)')
            elif b == ord('\\'):
                escaped.extend(b'\\\\')
            elif b == ord('\n'):
                escaped.extend(b'\\n')
            elif b == ord('\r'):
                escaped.extend(b'\\r')
            elif b == ord('\t'):
                escaped.extend(b'\\t')
            elif b == ord('\b'):
                escaped.extend(b'\\b')
            elif b == ord('\f'):
                escaped.extend(b'\\f')
            elif b < 32 or b > 126:
                escaped.extend(f'\\{b:03o}'.encode('ascii'))
            else:
                escaped.append(b)
        escaped.append(ord(')'))
        return bytes(escaped)


class PdfHexString(PdfObject):
    def __init__(self, value: bytes):
        self.value = value

    def to_bytes(self) -> bytes:
        return b'<' + self.value.hex().encode('ascii') + b'>'


class PdfName(PdfObject):
    def __init__(self, name: str):
        self.name = name

    def to_bytes(self) -> bytes:
        encoded = bytearray()
        encoded.append(ord('/'))
        for ch in self.name:
            code = ord(ch)
            if code < 33 or code > 126 or ch in '#%/()[]<>{}':
                encoded.extend(f'#{code:02X}'.encode('ascii'))
            else:
                encoded.append(code)
        return bytes(encoded)


class PdfArray(PdfObject):
    def __init__(self, items: Optional[List[PdfObject]] = None):
        self.items = items or []

    def append(self, item: PdfObject):
        self.items.append(item)

    def to_bytes(self) -> bytes:
        parts = [b'[']
        for i, item in enumerate(self.items):
            if i > 0:
                parts.append(b' ')
            parts.append(item.to_bytes())
        parts.append(b']')
        return b''.join(parts)


class PdfDictionary(PdfObject):
    def __init__(self, items: Optional[Dict[str, PdfObject]] = None):
        self.items: Dict[str, PdfObject] = items or {}

    def __setitem__(self, key: str, value: PdfObject):
        self.items[key] = value

    def __getitem__(self, key: str) -> PdfObject:
        return self.items[key]

    def __contains__(self, key: str) -> bool:
        return key in self.items

    def get(self, key: str, default: Optional[PdfObject] = None) -> Optional[PdfObject]:
        return self.items.get(key, default)

    def to_bytes(self) -> bytes:
        parts = [b'<<']
        first = True
        for key, value in self.items.items():
            if not first:
                parts.append(b'\n')
            first = False
            parts.append(PdfName(key).to_bytes())
            parts.append(b' ')
            parts.append(value.to_bytes())
        parts.append(b'>>')
        return b''.join(parts)


class PdfIndirectReference(PdfObject):
    def __init__(self, object_number: int):
        self.object_number = object_number
        self.generation = 0

    def to_bytes(self) -> bytes:
        return f"{self.object_number} {self.generation} R".encode('ascii')


class PdfIndirectObject:
    """PDF 间接对象（包含对象编号、版本号和对象内容）"""

    def __init__(self, object_number: int, obj: PdfObject, generation: int = 0):
        self.object_number = object_number
        self.generation = generation
        self.obj = obj
        self.offset = 0

    def to_bytes(self) -> bytes:
        header = f"{self.object_number} {self.generation} obj\n".encode('ascii')
        body = self.obj.to_bytes()
        footer = b'\nendobj\n'
        return header + body + footer


class PdfStream(PdfObject):
    """PDF 流对象（包含字典和流数据）"""

    def __init__(self, data: bytes, dictionary: Optional[PdfDictionary] = None):
        self.data = data
        self.dictionary = dictionary or PdfDictionary()

    def to_bytes(self) -> bytes:
        self.dictionary['Length'] = PdfNumber(len(self.data))
        return self.dictionary.to_bytes() + b'\nstream\n' + self.data + b'\nendstream'


class PdfContentBuilder:
    """构建 PDF 内容流（文本和图形绘制操作）"""

    def __init__(self):
        self._buffer = io.BytesIO()
        self._font_resource_ids: Dict[str, int] = {}

    def _write(self, data: bytes):
        self._buffer.write(data)

    def save_state(self):
        self._write(b'q\n')

    def restore_state(self):
        self._write(b'Q\n')

    def set_line_width(self, width: float):
        self._write(f"{width:.2f} w\n".encode('ascii'))

    def set_stroke_color(self, r: float, g: float, b: float):
        self._write(f"{r:.3f} {g:.3f} {b:.3f} RG\n".encode('ascii'))

    def set_fill_color(self, r: float, g: float, b: float):
        self._write(f"{r:.3f} {g:.3f} {b:.3f} rg\n".encode('ascii'))

    def move_to(self, x: float, y: float):
        self._write(f"{x:.2f} {y:.2f} m\n".encode('ascii'))

    def line_to(self, x: float, y: float):
        self._write(f"{x:.2f} {y:.2f} l\n".encode('ascii'))

    def rectangle(self, x: float, y: float, w: float, h: float):
        self._write(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re\n".encode('ascii'))

    def stroke(self):
        self._write(b'S\n')

    def fill(self):
        self._write(b'f\n')

    def fill_and_stroke(self):
        self._write(b'B\n')

    def begin_text(self):
        self._write(b'BT\n')

    def end_text(self):
        self._write(b'ET\n')

    def set_font(self, font_id: str, size: float):
        self._write(f"/{font_id} {size:.2f} Tf\n".encode('ascii'))

    def set_text_rise(self, rise: float):
        self._write(f"{rise:.2f} Ts\n".encode('ascii'))

    def set_text_matrix(self, a: float, b: float, c: float, d: float, e: float, f: float):
        self._write(f"{a:.4f} {b:.4f} {c:.4f} {d:.4f} {e:.2f} {f:.2f} Tm\n".encode('ascii'))

    def text_next_line(self, tx: float = 0.0, ty: float = 0.0):
        self._write(f"{tx:.2f} {ty:.2f} Td\n".encode('ascii'))

    def show_text(self, text: bytes):
        self._write(b'<')
        hex_text = text.hex().encode('ascii')
        self._write(hex_text)
        self._write(b'> Tj\n')

    def show_text_string(self, text: str):
        encoded = FontMetrics.to_pdf_encoding(text)
        self.show_text(encoded)

    def draw_rectangle(self, rect: Rectangle):
        self.save_state()
        if rect.line_width > 0:
            self.set_line_width(rect.line_width)
        if rect.stroke_color:
            self.set_stroke_color(*rect.stroke_color)
        if rect.fill_color:
            self.set_fill_color(*rect.fill_color)
        self.rectangle(rect.x, rect.y, rect.width, rect.height)
        if rect.fill_color and rect.stroke_color:
            self.fill_and_stroke()
        elif rect.fill_color:
            self.fill()
        elif rect.stroke_color:
            self.stroke()
        self.restore_state()

    def draw_line(self, line: Line):
        self.save_state()
        self.set_line_width(line.line_width)
        self.set_stroke_color(*line.color)
        self.move_to(line.x1, line.y1)
        self.line_to(line.x2, line.y2)
        self.stroke()
        self.restore_state()

    def draw_text_line(self, text_line: LayoutTextLine, font_map: Dict[StandardFont, str]):
        if not text_line.runs:
            return

        self.save_state()
        self.begin_text()

        for run in text_line.runs:
            if not run.text:
                continue

            font_id = font_map.get(run.style.font, 'F1')
            self.set_font(font_id, run.style.size)

            r, g, b = run.style.color
            self.set_fill_color(r, g, b)

            x = getattr(run, '_x', text_line.x)
            y = getattr(run, '_y', text_line.y)
            baseline_y = y + FontMetrics.ascender(run.style) * 0.0

            self.set_text_matrix(1, 0, 0, 1, x, y + run.style.size * 0.85)
            self.show_text_string(run.text)

        self.end_text()
        self.restore_state()

    def get_bytes(self) -> bytes:
        return self._buffer.getvalue()


class PdfWriter:
    """PDF 文件写入器：将排版好的文档序列化为 PDF 文件"""

    def __init__(self, pages: List[LayoutPage]):
        self.pages = pages
        self._objects: List[PdfIndirectObject] = []
        self._next_object_number = 1
        self._font_ids: Dict[StandardFont, str] = {}
        self._font_refs: Dict[StandardFont, PdfIndirectReference] = {}

    def _add_object(self, obj: PdfObject) -> PdfIndirectReference:
        object_number = self._next_object_number
        self._next_object_number += 1
        indirect = PdfIndirectObject(object_number, obj)
        self._objects.append(indirect)
        return PdfIndirectReference(object_number)

    def _collect_fonts(self) -> Set[StandardFont]:
        fonts: Set[StandardFont] = set()
        for page in self.pages:
            for line in page.text_lines:
                for run in line.runs:
                    fonts.add(run.style.font)
        return fonts

    def _create_font_objects(self):
        fonts = self._collect_fonts()
        if not fonts:
            fonts.add(StandardFont.HELVETICA)

        sorted_fonts = sorted(fonts, key=lambda f: f.value)
        for i, font in enumerate(sorted_fonts):
            font_id = f"F{i + 1}"
            self._font_ids[font] = font_id

            metrics = FontMetrics.get_font_metrics(font)
            width_array = PdfArray([PdfNumber(w) for w in FontMetrics.get_width_array(font)])

            font_dict = PdfDictionary()
            font_dict['Type'] = PdfName('Font')
            font_dict['Subtype'] = PdfName('Type1')
            font_dict['BaseFont'] = PdfName(font.value)
            font_dict['Encoding'] = PdfName('WinAnsiEncoding')

            descriptor = PdfDictionary()
            descriptor['Type'] = PdfName('FontDescriptor')
            descriptor['FontName'] = PdfName(font.value)
            descriptor['Ascent'] = PdfNumber(metrics['ascender'])
            descriptor['Descent'] = PdfNumber(metrics['descender'])
            descriptor['CapHeight'] = PdfNumber(metrics['cap_height'])
            descriptor['XHeight'] = PdfNumber(metrics['x_height'])
            descriptor['ItalicAngle'] = PdfNumber(metrics['italic_angle'])
            descriptor['Flags'] = PdfNumber(metrics['flags'])
            descriptor['StemV'] = PdfNumber(metrics['stem_v'])
            descriptor['FontBBox'] = PdfArray([PdfNumber(x) for x in metrics['bbox']])

            descriptor_ref = self._add_object(descriptor)
            font_dict['FontDescriptor'] = descriptor_ref
            font_dict['FirstChar'] = PdfNumber(0)
            font_dict['LastChar'] = PdfNumber(127)
            font_dict['Widths'] = self._add_object(width_array)

            font_ref = self._add_object(font_dict)
            self._font_refs[font] = font_ref

    def _build_page_content_stream(self, page: LayoutPage) -> bytes:
        builder = PdfContentBuilder()

        for graphic in page.graphics:
            if isinstance(graphic, Rectangle):
                builder.draw_rectangle(graphic)
            elif isinstance(graphic, Line):
                builder.draw_line(graphic)

        for text_line in page.text_lines:
            builder.draw_text_line(text_line, self._font_ids)

        return builder.get_bytes()

    def _create_page_tree(self):
        page_refs: List[PdfIndirectReference] = []

        for page in self.pages:
            content_data = self._build_page_content_stream(page)
            content_stream = PdfStream(content_data)
            content_ref = self._add_object(content_stream)

            font_resource_dict = PdfDictionary()
            for font, font_id in self._font_ids.items():
                font_resource_dict[font_id] = self._font_refs[font]

            resources = PdfDictionary()
            resources['Font'] = font_resource_dict

            page_dict = PdfDictionary()
            page_dict['Type'] = PdfName('Page')
            page_dict['Parent'] = None
            page_dict['MediaBox'] = PdfArray([
                PdfNumber(0), PdfNumber(0),
                PdfNumber(page.size.width), PdfNumber(page.size.height)
            ])
            page_dict['Resources'] = resources
            page_dict['Contents'] = content_ref

            page_ref = self._add_object(page_dict)
            page_refs.append(page_ref)

        kids_array = PdfArray(page_refs)
        pages_dict = PdfDictionary()
        pages_dict['Type'] = PdfName('Pages')
        pages_dict['Count'] = PdfNumber(len(page_refs))
        pages_dict['Kids'] = kids_array

        pages_ref = self._add_object(pages_dict)

        for i, page_ref in enumerate(page_refs):
            page_obj = self._objects[page_ref.object_number - 1]
            if isinstance(page_obj.obj, PdfDictionary):
                page_obj.obj['Parent'] = pages_ref

        return pages_ref, page_refs

    def _write_xref_table(self, buffer: io.BytesIO) -> int:
        xref_offset = buffer.tell()
        buffer.write(b'xref\n')

        total_objects = len(self._objects) + 1
        buffer.write(f"0 {total_objects}\n".encode('ascii'))

        buffer.write(b'0000000000 65535 f \n')

        for obj in self._objects:
            offset_str = f"{obj.offset:010d}"
            gen_str = f"{obj.generation:05d}"
            buffer.write(f"{offset_str} {gen_str} n \n".encode('ascii'))

        return xref_offset

    def _write_trailer(self, buffer: io.BytesIO, xref_offset: int, catalog_ref: PdfIndirectReference):
        total_objects = len(self._objects) + 1

        buffer.write(b'trailer\n')
        trailer_dict = PdfDictionary()
        trailer_dict['Size'] = PdfNumber(total_objects)
        trailer_dict['Root'] = catalog_ref
        buffer.write(trailer_dict.to_bytes())
        buffer.write(b'\n')

        buffer.write(b'startxref\n')
        buffer.write(f"{xref_offset}\n".encode('ascii'))
        buffer.write(b'%%EOF\n')

    def write(self, output_path: str):
        self._objects.clear()
        self._next_object_number = 1
        self._font_ids.clear()
        self._font_refs.clear()

        self._create_font_objects()
        pages_ref, _ = self._create_page_tree()

        catalog = PdfDictionary()
        catalog['Type'] = PdfName('Catalog')
        catalog['Pages'] = pages_ref
        catalog_ref = self._add_object(catalog)

        buffer = io.BytesIO()
        buffer.write(b'%PDF-1.4\n')
        buffer.write(b'%\xe2\xe3\xcf\xd3\n')

        for obj in self._objects:
            obj.offset = buffer.tell()
            buffer.write(obj.to_bytes())

        xref_offset = self._write_xref_table(buffer)
        self._write_trailer(buffer, xref_offset, catalog_ref)

        with open(output_path, 'wb') as f:
            f.write(buffer.getvalue())

    def write_to_stream(self, stream) -> int:
        tmp_path = '___tmp_pdf_output___.pdf'
        self.write(tmp_path)
        try:
            with open(tmp_path, 'rb') as f:
                data = f.read()
                stream.write(data)
                return len(data)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
