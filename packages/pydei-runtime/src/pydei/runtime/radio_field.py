"""The RadioGroup on screen: its label and one Radio for each option."""

from collections.abc import Mapping

import flet as ft

from .select_field import option_keys


@ft.control
class RadioField(ft.RadioGroup):
    def init(self) -> None:
        self._by_key: dict[str, object] = {}  # of each key, which Flet wants as a text
        self.title = ft.Text(visible=False)
        self.radios: list[ft.Radio] = []
        self.content = ft.Column([self.title, ft.Column()], spacing=4, tight=True)

    @property
    def choice(self) -> object:
        return self._by_key.get(self.value)

    @property
    def text(self) -> str:
        return next((radio.label for radio in self.radios if radio.value == self.value), "")

    def set_options(self, options: Mapping[object, str]) -> None:
        choice = self.choice
        self._by_key = option_keys(options)
        self.radios = [
            ft.Radio(value=key, label=text)
            for key, text in zip(self._by_key, options.values(), strict=True)
        ]
        self.set_choice(choice)

    def set_choice(self, value: object) -> None:
        """None if it is not one of the options, as can happen in the file."""
        self.value = next((k for k, v in self._by_key.items() if v == value), None)

    def set_look(
        self, label: str, horizontal: bool, style: ft.TextStyle, dim: bool, autofocus: bool
    ) -> None:
        self.title.value, self.title.visible, self.title.style = label, bool(label), style
        self.title.opacity = 0.38 if dim else 1
        for radio in self.radios:
            radio.label_style, radio.autofocus = style, False
        if autofocus and self.radios:
            chosen = (radio for radio in self.radios if radio.value == self.value)
            next(chosen, self.radios[0]).autofocus = True
        if horizontal:
            # Alone in a line that wraps, a Radio takes the whole width.
            each = [ft.Row([radio], tight=True) for radio in self.radios]
            line = ft.Row(each, spacing=16, run_spacing=0, wrap=True)
        else:
            line = ft.Column([*self.radios], spacing=0, tight=True)
        self.content.controls = [self.title, line]
