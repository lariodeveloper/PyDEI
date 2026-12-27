"""The Chart on screen, drawn by flet-charts. Only a form with a Chart imports this file: the
library is not in every project."""

import math
from collections.abc import Sequence
from decimal import Decimal

import flet as ft
import flet_charts as fc

from .numbers import number_text
from .updates import request_update

COLORS = ("#4F8FEA", "#F2A33A", "#4DB37E", "#D9606B", "#9A7BE0", "#3FB3C4")
_ON_COLORS = "#1B1B1B"
_TEXT = 12
_LETTER = 7  # about the width of one
_LONGEST = 120  # a label under the axis
_INTERVALS = 5
_WIDEST_BAR = 24
_SMALLEST_TITLE = 0.05  # of the pie

type Row = tuple[str, tuple[float | Decimal | None, ...]]


def scale(values: Sequence[float]) -> tuple[Decimal, int, int]:
    """The step of the axis, and its first and last lines, counted in steps. It always has 0."""
    low, high = min(0, *values, 0), max(0, *values, 0)
    if low == high:
        high = 1
    rough = (high - low) / _INTERVALS
    power = Decimal(1).scaleb(math.floor(math.log10(rough)))
    step = next(n * power for n in (1, 2, 5, 10) if n * power >= Decimal(rough) * Decimal("0.999"))
    return step, math.floor(low / float(step)), math.ceil(high / float(step))


def _decimals(step: Decimal) -> int:
    return max(0, -step.normalize().as_tuple().exponent)


def _cut(text: str, width: float | None = None) -> ft.Text:
    side = ft.TextAlign.CENTER
    ellipsis = ft.TextOverflow.ELLIPSIS
    return ft.Text(text, size=_TEXT, width=width, max_lines=1, overflow=ellipsis, text_align=side)


@ft.control
class ChartView(ft.Container):
    def init(self) -> None:
        self.kind = "bar"
        self.series: Sequence[str] = ()
        self.legend = True
        self.rows: tuple[Row, ...] = ()
        self._size = (400.0, 200.0)  # of the plot, until the screen says it
        self._over: int | None = None  # the slice under the mouse
        self.plot = ft.Container(expand=True, on_size_change=self._on_size)
        self.names = ft.Row(
            spacing=16, run_spacing=4, wrap=True, alignment=ft.MainAxisAlignment.CENTER
        )
        center = ft.CrossAxisAlignment.CENTER
        self.label = ft.Semantics(
            content=ft.Column([self.plot, self.names], spacing=8, horizontal_alignment=center)
        )
        self.content = self.label

    def _on_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        if (e.width, e.height) != self._size:
            self._size = (e.width, e.height)
            self.draw()
            request_update(self)

    def draw(self) -> None:
        self._over = None
        names = list(self.series)
        if self.kind == "pie":
            self.plot.content = self._pie()
            names = [label for label, _ in self.rows]
        elif not self.rows:
            self.plot.content = None
        else:
            self.plot.content = self._axes()
        self.names.visible = self.legend and bool(names)
        self.names.controls = [
            ft.Row([ft.Container(width=12, height=12, bgcolor=_color(i), border_radius=3), text])
            for i, text in enumerate(_cut(name) for name in names)
        ]
        for name in self.names.controls:
            name.tight, name.spacing = True, 6

    def _axes(self) -> fc.BarChart | fc.LineChart:
        """Everything is counted in steps: with whole numbers, no line of the axis is lost to
        the way a computer writes 0.1."""
        count = max(len(self.series), 1)
        rows = [(label, values[:count]) for label, values in self.rows]
        found = [float(v) for _, values in rows for v in values if v is not None]
        step, first, last = scale(found)
        texts = [(i, number_text(i * step, _decimals(step))) for i in range(first, last + 1)]
        side = max(len(text) for _, text in texts) * _LETTER + 12
        self._places = 2 if any(v % 1 for v in found) else 0
        self._places = max(self._places, _decimals(step) and _decimals(step) + 1)

        width = max(self._size[0] - side, 1)
        is_line = self.kind == "line"
        slot = width / len(rows)
        longest = min(max(len(label) for label, _ in rows) * _LETTER + 8, _LONGEST)
        every = math.ceil(longest / slot)
        labels = [
            fc.ChartAxisLabel(value=i, label=_cut(label, longest))
            for i, (label, _) in enumerate(rows)
            if i % every == 0
        ]
        axes = {
            "min_y": first,
            "max_y": last,
            "left_axis": fc.ChartAxis(
                labels=[fc.ChartAxisLabel(value=i, label=_cut(text)) for i, text in texts],
                label_size=side,
                label_spacing=1,
            ),
            "bottom_axis": fc.ChartAxis(
                labels=labels, label_size=24, label_spacing=1, show_min=False, show_max=False
            ),
            "border": ft.Border(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            "horizontal_grid_lines": fc.ChartGridLines(
                interval=1, color=ft.Colors.OUTLINE_VARIANT, width=1
            ),
        }
        draw = self._lines if is_line else self._bars
        return draw(rows, count, float(step), slot, axes)

    def _tip(self, column: int, value: float | Decimal) -> str:
        text = number_text(Decimal(str(value)), self._places)
        return f"{self.series[column]}: {text}" if self.series else text

    def _bars(self, rows, count: int, step: float, slot: float, axes: dict) -> fc.BarChart:
        width = min(max(slot * 0.7 / count, 1), _WIDEST_BAR)

        def bar(i: int, label: str, value: float | Decimal) -> fc.BarChartRod:
            up, down = (3, 0) if value >= 0 else (0, 3)
            tip = fc.BarChartRodTooltip(
                text=f"{label}\n{self._tip(i, value)}", text_style=_tip_style()
            )
            return fc.BarChartRod(
                to_y=float(value) / step,
                color=_color(i),
                width=width,
                border_radius=ft.BorderRadius(up, up, down, down),
                tooltip=tip,
            )

        groups = [
            fc.BarChartGroup(
                x=x,
                spacing=min(slot * 0.05, 4),
                rods=[bar(i, label, v) for i, v in enumerate(values) if v is not None],
            )
            for x, (label, values) in enumerate(rows)
        ]
        tooltip = fc.BarChartTooltip(
            bgcolor=ft.Colors.INVERSE_SURFACE,
            fit_inside_horizontally=True,
            fit_inside_vertically=True,
        )
        return fc.BarChart(
            groups=groups,
            group_alignment=ft.MainAxisAlignment.SPACE_AROUND,
            tooltip=tooltip,
            **axes,
        )

    def _lines(self, rows, count: int, step: float, slot: float, axes: dict) -> fc.LineChart:
        def point(x: int, i: int, value: float | Decimal) -> fc.LineChartDataPoint:
            tip = fc.LineChartDataPointTooltip(text=self._tip(i, value), text_style=_tip_style())
            return fc.LineChartDataPoint(x, float(value) / step, tooltip=tip)

        lines = [
            fc.LineChartData(
                color=_color(i),
                stroke_width=3,
                point=slot > 12,
                selected_below_line=fc.ChartPointLine(color=ft.Colors.OUTLINE, width=1),
                points=[
                    point(x, i, values[i])
                    for x, (_, values) in enumerate(rows)
                    if i < len(values) and values[i] is not None
                ],
            )
            for i in range(count)
        ]
        tooltip = fc.LineChartTooltip(
            bgcolor=ft.Colors.INVERSE_SURFACE,
            max_width=240,
            fit_inside_horizontally=True,
            fit_inside_vertically=True,
        )
        # The first and the last labels need room for a half of them.
        ends = {"min_x": -0.5, "max_x": len(rows) - 0.5}
        return fc.LineChart(data_series=lines, tooltip=tooltip, **ends, **axes)

    def _pie(self) -> fc.PieChart:
        values = [float(values[0] or 0) if values else 0 for _, values in self.rows]
        total = sum(values)
        self._places = 2 if any(v % 1 for v in values) else 0
        self._shares = [
            f"{v / total:.0%}" if total and v / total >= _SMALLEST_TITLE else "" for v in values
        ]
        return fc.PieChart(
            sections_space=2,
            center_space_radius=0,
            on_event=self._on_pie,
            sections=[
                fc.PieChartSection(
                    value,
                    color=_color(i),
                    radius=max(min(self._size) / 2 - 4, 1),
                    title=self._shares[i],
                    title_style=ft.TextStyle(size=13, color=_ON_COLORS, weight=ft.FontWeight.W_600),
                )
                for i, value in enumerate(values)
            ],
        )

    def _on_pie(self, e: fc.PieChartEvent) -> None:
        """The slice under the mouse shows its value: flet-charts has no tooltip for it."""
        over = e.section_index
        over = over if over is not None and 0 <= over < len(self.rows) else None
        if over == self._over:
            return
        self._over = over
        for i, slice_ in enumerate(self.plot.content.sections):
            slice_.title = self._shares[i]
            if i == over:
                slice_.title = number_text(Decimal(str(self.rows[i][1][0])), self._places)
        request_update(self.plot.content)


def _color(i: int) -> str:
    return COLORS[i % len(COLORS)]


def _tip_style() -> ft.TextStyle:
    return ft.TextStyle(size=_TEXT, color=ft.Colors.ON_INVERSE_SURFACE)
