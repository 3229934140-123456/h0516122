"""
PDF 生成引擎 - 字体处理模块
内置 PDF 标准 14 种字体的度量数据
提供字符宽度测量、编码处理等功能
"""

from typing import Dict, Optional
from .document_model import StandardFont, TextStyle


_STANDARD_FONT_METRICS: Dict[str, Dict] = {}


def _init_times_roman():
    widths = {}
    default_width = 600
    width_map = {
        ' ': 250, '!': 333, '"': 408, '#': 500, '$': 500, '%': 833, '&': 778, "'": 214,
        '(': 333, ')': 333, '*': 500, '+': 564, ',': 250, '-': 333, '.': 250, '/': 278,
        '0': 500, '1': 500, '2': 500, '3': 500, '4': 500, '5': 500, '6': 500, '7': 500,
        '8': 500, '9': 500, ':': 278, ';': 278, '<': 564, '=': 564, '>': 564, '?': 444,
        '@': 921,
        'A': 722, 'B': 667, 'C': 667, 'D': 722, 'E': 611, 'F': 556, 'G': 722, 'H': 722,
        'I': 278, 'J': 444, 'K': 667, 'L': 556, 'M': 833, 'N': 722, 'O': 778, 'P': 667,
        'Q': 778, 'R': 722, 'S': 611, 'T': 556, 'U': 722, 'V': 722, 'W': 944, 'X': 667,
        'Y': 667, 'Z': 611,
        '[': 278, '\\': 278, ']': 278, '^': 469, '_': 500, '`': 333,
        'a': 444, 'b': 500, 'c': 444, 'd': 500, 'e': 444, 'f': 278, 'g': 500, 'h': 500,
        'i': 222, 'j': 222, 'k': 444, 'l': 222, 'm': 722, 'n': 500, 'o': 500, 'p': 500,
        'q': 500, 'r': 333, 's': 389, 't': 278, 'u': 500, 'v': 444, 'w': 667, 'x': 444,
        'y': 444, 'z': 389,
        '{': 480, '|': 260, '}': 480, '~': 541,
    }
    for i in range(128):
        c = chr(i)
        widths[i] = width_map.get(c, default_width)
    return {
        'widths': widths,
        'ascender': 683,
        'descender': -217,
        'cap_height': 650,
        'x_height': 441,
        'bbox': [-168, -218, 1000, 898],
        'italic_angle': 0,
        'flags': 34,
        'stem_v': 82,
    }


def _init_helvetica():
    widths = {}
    default_width = 600
    width_map = {
        ' ': 278, '!': 278, '"': 355, '#': 556, '$': 556, '%': 889, '&': 667, "'": 191,
        '(': 333, ')': 333, '*': 389, '+': 584, ',': 267, '-': 333, '.': 267, '/': 278,
        '0': 556, '1': 556, '2': 556, '3': 556, '4': 556, '5': 556, '6': 556, '7': 556,
        '8': 556, '9': 556, ':': 278, ';': 278, '<': 584, '=': 584, '>': 584, '?': 556,
        '@': 1015,
        'A': 667, 'B': 667, 'C': 722, 'D': 722, 'E': 667, 'F': 611, 'G': 778, 'H': 722,
        'I': 278, 'J': 500, 'K': 667, 'L': 556, 'M': 833, 'N': 722, 'O': 778, 'P': 667,
        'Q': 778, 'R': 722, 'S': 667, 'T': 611, 'U': 722, 'V': 667, 'W': 944, 'X': 667,
        'Y': 667, 'Z': 611,
        '[': 278, '\\': 278, ']': 278, '^': 469, '_': 556, '`': 333,
        'a': 556, 'b': 556, 'c': 500, 'd': 556, 'e': 556, 'f': 278, 'g': 556, 'h': 556,
        'i': 222, 'j': 222, 'k': 500, 'l': 222, 'm': 833, 'n': 556, 'o': 556, 'p': 556,
        'q': 556, 'r': 333, 's': 278, 't': 333, 'u': 556, 'v': 500, 'w': 722, 'x': 500,
        'y': 500, 'z': 278,
        '{': 394, '|': 260, '}': 394, '~': 584,
    }
    for i in range(128):
        c = chr(i)
        widths[i] = width_map.get(c, default_width)
    return {
        'widths': widths,
        'ascender': 718,
        'descender': -207,
        'cap_height': 718,
        'x_height': 523,
        'bbox': [-166, -225, 1000, 931],
        'italic_angle': 0,
        'flags': 32,
        'stem_v': 88,
    }


def _init_courier():
    widths = {}
    for i in range(128):
        widths[i] = 600
    return {
        'widths': widths,
        'ascender': 629,
        'descender': -157,
        'cap_height': 562,
        'x_height': 426,
        'bbox': [-23, -250, 715, 805],
        'italic_angle': 0,
        'flags': 1,
        'stem_v': 64,
    }


def _scale_italic(base_metrics: Dict, italic_angle: float) -> Dict:
    m = dict(base_metrics)
    m['italic_angle'] = italic_angle
    m['flags'] = m['flags'] | 64
    return m


def _scale_bold(base_metrics: Dict, stem_v: int) -> Dict:
    m = dict(base_metrics)
    m['stem_v'] = stem_v
    m['flags'] = m['flags'] | 2
    m['widths'] = dict(base_metrics['widths'])
    return m


def _init_fonts():
    times_roman = _init_times_roman()
    times_bold = _scale_bold(times_roman, 136)
    times_italic = _scale_italic(times_roman, -15.5)
    times_bold_italic = _scale_italic(_scale_bold(times_roman, 136), -15.5)

    helvetica = _init_helvetica()
    helvetica_bold = _scale_bold(helvetica, 140)
    helvetica_oblique = _scale_italic(helvetica, -12)
    helvetica_bold_oblique = _scale_italic(_scale_bold(helvetica, 140), -12)

    courier = _init_courier()
    courier_bold = _scale_bold(courier, 106)
    courier_oblique = _scale_italic(courier, -12)
    courier_bold_oblique = _scale_italic(_scale_bold(courier, 106), -12)

    symbol_widths = {}
    for i in range(128):
        symbol_widths[i] = 600
    symbol = {
        'widths': symbol_widths,
        'ascender': 690,
        'descender': -180,
        'cap_height': 690,
        'x_height': 440,
        'bbox': [-180, -293, 1090, 1010],
        'italic_angle': 0,
        'flags': 4,
        'stem_v': 88,
    }

    zapf_widths = {}
    for i in range(128):
        zapf_widths[i] = 600
    zapf_dingbats = {
        'widths': zapf_widths,
        'ascender': 705,
        'descender': -195,
        'cap_height': 705,
        'x_height': 470,
        'bbox': [-1, -143, 981, 820],
        'italic_angle': 0,
        'flags': 4,
        'stem_v': 88,
    }

    _STANDARD_FONT_METRICS[StandardFont.TIMES_ROMAN.value] = times_roman
    _STANDARD_FONT_METRICS[StandardFont.TIMES_BOLD.value] = times_bold
    _STANDARD_FONT_METRICS[StandardFont.TIMES_ITALIC.value] = times_italic
    _STANDARD_FONT_METRICS[StandardFont.TIMES_BOLD_ITALIC.value] = times_bold_italic
    _STANDARD_FONT_METRICS[StandardFont.HELVETICA.value] = helvetica
    _STANDARD_FONT_METRICS[StandardFont.HELVETICA_BOLD.value] = helvetica_bold
    _STANDARD_FONT_METRICS[StandardFont.HELVETICA_OBLIQUE.value] = helvetica_oblique
    _STANDARD_FONT_METRICS[StandardFont.HELVETICA_BOLD_OBLIQUE.value] = helvetica_bold_oblique
    _STANDARD_FONT_METRICS[StandardFont.COURIER.value] = courier
    _STANDARD_FONT_METRICS[StandardFont.COURIER_BOLD.value] = courier_bold
    _STANDARD_FONT_METRICS[StandardFont.COURIER_OBLIQUE.value] = courier_oblique
    _STANDARD_FONT_METRICS[StandardFont.COURIER_BOLD_OBLIQUE.value] = courier_bold_oblique
    _STANDARD_FONT_METRICS[StandardFont.SYMBOL.value] = symbol
    _STANDARD_FONT_METRICS[StandardFont.ZAPF_DINGBATS.value] = zapf_dingbats


_init_fonts()


class FontMetrics:
    """字体度量类，提供字符宽度测量等功能"""

    @staticmethod
    def get_font_metrics(font: StandardFont) -> Dict:
        return _STANDARD_FONT_METRICS[font.value]

    @staticmethod
    def char_width(char: str, style: TextStyle) -> float:
        metrics = _STANDARD_FONT_METRICS[style.font.value]
        code = ord(char)
        if 0 <= code < 128:
            glyph_width = metrics['widths'].get(code, 600)
        else:
            glyph_width = 600
        return glyph_width * style.size / 1000.0

    @staticmethod
    def string_width(text: str, style: TextStyle) -> float:
        total = 0.0
        for char in text:
            total += FontMetrics.char_width(char, style)
        return total

    @staticmethod
    def ascender(style: TextStyle) -> float:
        metrics = _STANDARD_FONT_METRICS[style.font.value]
        return metrics['ascender'] * style.size / 1000.0

    @staticmethod
    def descender(style: TextStyle) -> float:
        metrics = _STANDARD_FONT_METRICS[style.font.value]
        return metrics['descender'] * style.size / 1000.0

    @staticmethod
    def cap_height(style: TextStyle) -> float:
        metrics = _STANDARD_FONT_METRICS[style.font.value]
        return metrics['cap_height'] * style.size / 1000.0

    @staticmethod
    def x_height(style: TextStyle) -> float:
        metrics = _STANDARD_FONT_METRICS[style.font.value]
        return metrics['x_height'] * style.size / 1000.0

    @staticmethod
    def line_height(style: TextStyle) -> float:
        return style.line_height

    @staticmethod
    def to_pdf_encoding(text: str) -> bytes:
        result = bytearray()
        for ch in text:
            code = ord(ch)
            if code < 128:
                result.append(code)
            elif code < 256:
                result.append(code)
            else:
                result.append(63)
        return bytes(result)

    @staticmethod
    def get_width_array(font: StandardFont) -> list:
        metrics = _STANDARD_FONT_METRICS[font.value]
        return [metrics['widths'][i] for i in range(128)]
