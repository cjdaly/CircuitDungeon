# SPDX-License-Identifier: MIT
"""The post-game's scoreboard -- cd-342.59.

A yellow comic panel in the middle, a row for each treat (ROWS to a column,
then a second column -- v1.2's six treats are three rows of two): its picture
and how many you have beside it: up after you open a present (the treat you just got in red), or
when you tap the tree. A beat like any other (beats.Beat.score): it goes when
you tap or after a few seconds.

The numbers are pixel digits from a tiny bitmap built here, not text: no font
to lay out, so nothing deep on the stack (tests/test_frames.py), and chunky
pixels like the art. comic.Stage builds this the first time a scoreboard
beat comes up -- only the post-game has one -- so the main game never loads it.
"""
import displayio
import vectorio

_INK = 0x140C1C
_YELLOW = 0xDAD45E
_RED = 0xD04648

# 5x7 digits, drawn at _DIGIT_SCALE; each tile has a blank column after it.
_DIGITS = (
    ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
)
_DIGIT_W, _DIGIT_H = 6, 7  # a tile: the digit and a blank column
_BLANK = len(_DIGITS)  # the tile after the digits is empty
_DIGIT_SCALE = 3
MAX_DIGITS = 3  # 999 of anything is plenty

_ICON_PX = 32
_ICON_GAP = 6  # between a picture and its number
_ROW_GAP = 4
_COL_GAP = 10  # between one column's numbers and the next column's pictures
ROWS = 3  # treats to a column: three rows fit between the room name and the rim
_PAD_X, _PAD_Y = 10, 6
_BORDER = 2
_MIDDLE = (120, 128)  # three rows: the top clear of the room name (nav_view, y 50)


def _digit_sheet():
    sheet = displayio.Bitmap(_DIGIT_W * (_BLANK + 1), _DIGIT_H, 2)
    for d, rows in enumerate(_DIGITS):
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == "1":
                    sheet[d * _DIGIT_W + x, y] = 1
    return sheet


def _solid(color):
    palette = displayio.Palette(1)
    palette[0] = color
    return palette


def _palette(color):
    """A digit's colours: see-through, and `color`."""
    palette = displayio.Palette(2)
    palette[0] = 0
    palette.make_transparent(0)
    palette[1] = color
    return palette


def digits_of(count):
    """The tiles for `count`, MAX_DIGITS long, the unused ones blank at the end."""
    text = str(min(max(count, 0), 10 ** MAX_DIGITS - 1))
    return [int(ch) for ch in text] + [_BLANK] * (MAX_DIGITS - len(text))


def _width(digits):
    """A column's width: picture, gap, and `digits` digits."""
    return _ICON_PX + _ICON_GAP + digits * _DIGIT_W * _DIGIT_SCALE - _DIGIT_SCALE


def column_widths(counts):
    """Each column's width (ROWS counts to a column): as wide as its longest count."""
    return [_width(max(MAX_DIGITS - digits_of(c).count(_BLANK) for c in counts[i:i + ROWS]))
            for i in range(0, len(counts), ROWS)]


def panel_rect(counts):
    """(x0, y0, x1, y1) of the whole panel, border and all, for `counts`: ROWS
    rows at most, as many columns as that takes."""
    widths = column_widths(counts)
    width = sum(widths) + _COL_GAP * (len(widths) - 1) + 2 * (_PAD_X + _BORDER)
    rows = min(len(counts), ROWS)
    height = rows * (_ICON_PX + _ROW_GAP) - _ROW_GAP + 2 * (_PAD_Y + _BORDER)
    x0 = _MIDDLE[0] - width // 2
    y0 = _MIDDLE[1] - height // 2
    return x0, y0, x0 + width, y0 + height


class Scoreboard:
    """Owns `.group` (hidden till show()). show(score): score is beats.Beat.score."""

    def __init__(self, parent):
        self.group = displayio.Group()
        self.group.hidden = True
        parent.append(self.group)
        self._border = vectorio.Rectangle(pixel_shader=_solid(_INK), width=1, height=1,
                                          x=0, y=0)
        self._fill = vectorio.Rectangle(pixel_shader=_solid(_YELLOW), width=1, height=1,
                                        x=0, y=0)
        self.group.append(self._border)
        self.group.append(self._fill)
        self._sheet = _digit_sheet()
        self._ink, self._red = _palette(_INK), _palette(_RED)
        self._icons = []  # TileGrids, made on the first show (they need the sheet)
        self._numbers = []

    def _column(self, icon):
        sheet, palette, tile, px = icon
        grid = displayio.TileGrid(sheet, pixel_shader=palette, width=1, height=1,
                                  tile_width=px, tile_height=px, default_tile=tile)
        self.group.append(grid)
        self._icons.append(grid)
        number = displayio.Group(scale=_DIGIT_SCALE)
        number.append(displayio.TileGrid(self._sheet, pixel_shader=self._ink,
                                         width=MAX_DIGITS, height=1, tile_width=_DIGIT_W,
                                         tile_height=_DIGIT_H, default_tile=_BLANK))
        self.group.append(number)
        self._numbers.append(number)

    def show(self, score):
        """((icon, count, new), ...): icon is SceneView.icon()'s (sheet, palette,
        tile, px); `new`, the one that just went up, is drawn in red."""
        while len(self._icons) < len(score):
            self._column(score[len(self._icons)][0])
        counts = [count for _icon, count, _new in score]
        x0, y0, x1, y1 = panel_rect(counts)
        self._border.x, self._border.y = x0, y0
        self._border.width, self._border.height = x1 - x0, y1 - y0
        self._fill.x, self._fill.y = x0 + _BORDER, y0 + _BORDER
        self._fill.width, self._fill.height = x1 - x0 - 2 * _BORDER, y1 - y0 - 2 * _BORDER
        left = x0 + _BORDER + _PAD_X
        widths = column_widths(counts)
        for i, (icon, count, new) in enumerate(score):
            column, row = divmod(i, ROWS)
            x = left + sum(widths[:column]) + _COL_GAP * column
            top = y0 + _BORDER + _PAD_Y + row * (_ICON_PX + _ROW_GAP)
            grid = self._icons[i]
            grid[0] = icon[2]
            grid.x, grid.y = x, top
            grid.hidden = False
            number = self._numbers[i]
            number.hidden = False
            number.x = x + _ICON_PX + _ICON_GAP
            number.y = top + (_ICON_PX - _DIGIT_H * _DIGIT_SCALE) // 2
            digits = number[0]
            digits.pixel_shader = self._red if new else self._ink
            for j, tile in enumerate(digits_of(count)):
                digits[j] = tile
        for extra in self._icons[len(score):] + self._numbers[len(score):]:
            extra.hidden = True
        self.group.hidden = False
        return x0, y0, x1, y1
