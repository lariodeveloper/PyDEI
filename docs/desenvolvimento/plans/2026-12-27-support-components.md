# Componentes de apoio: plano

**Spec:** `docs/desenvolvimento/specs/2026-12-27-support-components-design.md`

## PR 1: RadioGroup, ProgressBar e StatusBar

1. **core:** os três no registro; lugar da StatusBar; `value` do RadioGroup conferido como o do Select.
2. **designer:** `ops.home` e `_insert` mantêm a StatusBar no fim; uma só de MenuBar e StatusBar, também ao colar; Label inicial.
3. **runtime:** `radio_field.py`; `_Choice` com o que Select e RadioGroup têm em comum; barra de baixo em `_with_bars`.
4. **studio:** paleta, área de design sem foco, lista de `value` no Inspector, menu do botão direito.
5. Conferência em janelas reais, guia, documentos e suítes.

## PR 2: Chart

1. **core/designer:** o Chart no registro; "charts" em `LIBRARIES`, fora dos projetos novos.
2. **runtime:** `chart.py`, importado só quando há um Chart; erro claro sem a biblioteca.
3. **cliente:** `flet-charts` no `pyproject.toml.in` e no Studio; recompilar.
4. **studio:** amostra na área de design e no preview; aviso sem a biblioteca.
5. Conferência, guia, documentos e suítes.
