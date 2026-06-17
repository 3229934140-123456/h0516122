"""
PDF 生成引擎 - 布局引擎模块
负责将文档内容排版到页面上：
- 文本流处理与换行
- 对齐方式(左、中、右、两端)
- 分页逻辑
- 图形定位
"""

from typing import List, Tuple
from .document_model import (
    Document, LayoutPage, LayoutTextLine, Paragraph, TextRun,
    GraphicsObject, Rectangle, Line, Alignment, TextStyle,
    PageMargins, Size, Rect
)
from .font_metrics import FontMetrics


class LineBreakResult:
    def __init__(self, runs: List[TextRun], width: float, remaining: str, run_remaining: TextRun):
        self.runs = runs
        self.width = width
        self.remaining = remaining
        self.run_remaining = run_remaining


class LayoutEngine:
    """布局引擎：将文档内容排版到页面"""

    def __init__(self, document: Document):
        self.document = document

    def layout(self) -> List[LayoutPage]:
        pages: List[LayoutPage] = []
        current_page = self._create_page(1)
        current_y = current_page.content_area.top
        current_page_index = 1

        for item in self.document.content:
            if isinstance(item, Paragraph):
                result = self._layout_paragraph(
                    item, current_page, current_y, pages
                )
                current_page, current_y, current_page_index = result
            elif isinstance(item, GraphicsObject):
                result = self._layout_graphic(
                    item, current_page, current_y, pages
                )
                current_page, current_y, current_page_index = result

        if current_page.text_lines or current_page.graphics:
            pages.append(current_page)

        self.document.pages = pages
        return pages

    def _create_page(self, page_number: int) -> LayoutPage:
        size = self.document.default_page_size
        margins = self.document.default_margins
        content_area = Rect(
            x=margins.left,
            y=margins.bottom,
            width=size.width - margins.left - margins.right,
            height=size.height - margins.top - margins.bottom
        )
        return LayoutPage(
            page_number=page_number,
            size=size,
            margins=margins,
            content_area=content_area
        )

    def _layout_paragraph(
        self,
        paragraph: Paragraph,
        current_page: LayoutPage,
        current_y: float,
        pages: List[LayoutPage]
    ) -> Tuple[LayoutPage, float, int]:
        if paragraph.space_before > 0:
            current_y -= paragraph.space_before

        lines = self._wrap_paragraph(paragraph, current_page.content_area.width)
        line_height = self._paragraph_line_height(paragraph)

        for line in lines:
            if current_y - line_height < current_page.content_area.bottom:
                pages.append(current_page)
                current_page = self._create_page(len(pages) + 1)
                current_y = current_page.content_area.top

            line_y = current_y - line_height
            layout_line = self._align_line(line, paragraph, current_page.content_area, line_y)
            current_page.text_lines.append(layout_line)
            current_y = line_y

        if paragraph.space_after > 0:
            current_y -= paragraph.space_after

        return current_page, current_y, current_page.page_number

    def _layout_graphic(
        self,
        graphic: GraphicsObject,
        current_page: LayoutPage,
        current_y: float,
        pages: List[LayoutPage]
    ) -> Tuple[LayoutPage, float, int]:
        if isinstance(graphic, Rectangle):
            height = graphic.height
        elif isinstance(graphic, Line):
            height = max(graphic.y1, graphic.y2) - min(graphic.y1, graphic.y2) + graphic.line_width
        else:
            height = 10

        if current_y - height < current_page.content_area.bottom:
            pages.append(current_page)
            current_page = self._create_page(len(pages) + 1)
            current_y = current_page.content_area.top

        if isinstance(graphic, Rectangle):
            positioned = Rectangle(
                x=current_page.content_area.x + graphic.x,
                y=current_y - graphic.height,
                width=graphic.width,
                height=graphic.height,
                stroke_color=graphic.stroke_color,
                fill_color=graphic.fill_color,
                line_width=graphic.line_width
            )
            current_page.graphics.append(positioned)
            current_y -= graphic.height
        elif isinstance(graphic, Line):
            min_y = min(graphic.y1, graphic.y2)
            max_y = max(graphic.y1, graphic.y2)
            base_y = current_y - max_y
            positioned = Line(
                x1=current_page.content_area.x + graphic.x1,
                y1=base_y + graphic.y1,
                x2=current_page.content_area.x + graphic.x2,
                y2=base_y + graphic.y2,
                color=graphic.color,
                line_width=graphic.line_width
            )
            current_page.graphics.append(positioned)
            current_y -= (max_y - min_y + graphic.line_width)

        return current_page, current_y, current_page.page_number

    def _paragraph_line_height(self, paragraph: Paragraph) -> float:
        if not paragraph.runs:
            return self.document.default_style.line_height
        return max(run.style.line_height for run in paragraph.runs)

    def _wrap_paragraph(self, paragraph: Paragraph, max_width: float) -> List[List[TextRun]]:
        wrapped_lines: List[List[TextRun]] = []
        current_line: List[TextRun] = []
        current_width = 0.0
        first_line = True

        for run in paragraph.runs:
            remaining = run.text
            style = run.style

            while remaining:
                break_result = self._find_break(
                    remaining, style, max_width - current_width,
                    first_line and paragraph.indent > 0
                )

                if first_line and paragraph.indent > 0:
                    indent_run = TextRun(text='', style=style)
                    indent_run._indent_width = paragraph.indent
                    current_line.append(indent_run)
                    current_width += paragraph.indent
                    first_line = False

                if break_result.runs:
                    current_line.extend(break_result.runs)
                    current_width += break_result.width

                if break_result.remaining:
                    wrapped_lines.append(current_line)
                    current_line = []
                    current_width = 0.0
                    remaining = break_result.remaining
                else:
                    remaining = ''

        if current_line:
            wrapped_lines.append(current_line)

        if not wrapped_lines:
            wrapped_lines.append([TextRun(text='', style=self.document.default_style)])

        return wrapped_lines

    def _find_break(
        self,
        text: str,
        style: TextStyle,
        max_width: float,
        has_indent: bool
    ) -> LineBreakResult:
        if max_width <= 0 and not has_indent:
            max_width = FontMetrics.string_width('M', style) * 10

        if '\n' in text:
            idx = text.index('\n')
            line_text = text[:idx]
            remaining = text[idx + 1:]
            return LineBreakResult(
                [TextRun(text=line_text, style=style)],
                FontMetrics.string_width(line_text, style),
                remaining,
                TextRun(text=remaining, style=style)
            )

        words = text.split(' ')
        result_words: List[str] = []
        result_width = 0.0
        space_width = FontMetrics.char_width(' ', style)
        found_break = False
        remaining_start = 0

        for i, word in enumerate(words):
            word_width = FontMetrics.string_width(word, style)
            separator_width = space_width if result_words else 0.0
            total_width = result_width + separator_width + word_width

            if total_width <= max_width or not result_words:
                result_words.append(word)
                result_width = total_width
            else:
                found_break = True
                break

        if result_words:
            line_text = ' '.join(result_words)
        else:
            line_text = ''
            current = 0
            for ch in text:
                if result_width + FontMetrics.char_width(ch, style) <= max_width or current == 0:
                    line_text += ch
                    result_width += FontMetrics.char_width(ch, style)
                    current += 1
                else:
                    found_break = True
                    break

        if found_break:
            consumed = len(line_text)
            remaining_start = consumed
            if remaining_start < len(text) and text[remaining_start] == ' ':
                remaining_start += 1
            remaining = text[remaining_start:]
        else:
            remaining = ''

        return LineBreakResult(
            [TextRun(text=line_text, style=style)],
            result_width,
            remaining,
            TextRun(text=remaining, style=style)
        )

    def _split_words(self, text: str) -> List[str]:
        words: List[str] = []
        current = ''
        for ch in text:
            if ch == ' ':
                if current:
                    words.append(current)
                    current = ''
                if words and words[-1] != ' ':
                    words.append(' ')
            elif ch == '\n':
                if current:
                    words.append(current)
                    current = ''
                words.append('\n')
            elif ch == '-':
                current += ch
                words.append(current)
                current = ''
            else:
                current += ch
        if current:
            words.append(current)
        return words

    def _align_line(
        self,
        line_runs: List[TextRun],
        paragraph: Paragraph,
        content_area: Rect,
        line_y: float
    ) -> LayoutTextLine:
        total_width = 0.0
        space_count = 0

        for run in line_runs:
            width = getattr(run, '_indent_width', None)
            if width is not None:
                total_width += width
            else:
                run_width = FontMetrics.string_width(run.text, run.style)
                total_width += run_width
                space_count += run.text.count(' ')

        available_width = content_area.width
        x_offset = content_area.x

        if paragraph.alignment == Alignment.RIGHT:
            x_offset += (available_width - total_width)
        elif paragraph.alignment == Alignment.CENTER:
            x_offset += (available_width - total_width) / 2
        elif paragraph.alignment == Alignment.JUSTIFY:
            is_last_line = True
            if space_count > 0 and total_width > available_width * 0.75 and not is_last_line:
                extra_space = (available_width - total_width) / space_count
            else:
                extra_space = 0
        else:
            pass

        line_height = max(run.style.line_height for run in line_runs) if line_runs else self.document.default_style.line_height

        layout_line = LayoutTextLine(
            x=x_offset,
            y=line_y,
            width=total_width if paragraph.alignment != Alignment.JUSTIFY else available_width,
            height=line_height,
            runs=[]
        )

        current_x = x_offset
        for run in line_runs:
            indent_width = getattr(run, '_indent_width', None)
            if indent_width is not None:
                current_x += indent_width
                continue

            run_width = FontMetrics.string_width(run.text, run.style)
            positioned_run = TextRun(text=run.text, style=run.style)
            positioned_run._x = current_x
            positioned_run._y = line_y
            layout_line.runs.append(positioned_run)
            current_x += run_width

            if paragraph.alignment == Alignment.JUSTIFY and space_count > 0:
                spaces_in_run = run.text.count(' ')
                if spaces_in_run > 0:
                    extra_space = 0
                    if total_width > 0 and total_width < available_width * 0.9:
                        extra_space = (available_width - total_width) / space_count
                    current_x += spaces_in_run * extra_space

        return layout_line
