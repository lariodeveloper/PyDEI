# Guia do usuário em inglês (tarefa 14)

Tarefa 14 de `TAREFAS02.md`. Desenho aprovado pelo usuário em 24/12/2026. Por ser só documentação, não há plano separado.

## Decisões do usuário

- **Idioma do site:** um site só, em inglês, com o guia primeiro e os documentos de desenvolvimento numa seção em português. Recusado o plugin de dois idiomas, que dobraria a manutenção.
- **Publicação:** GitHub Pages já na 0.2, só a partir do `main`, pelo GitHub Actions. O site mostra sempre a versão lançada.

## Desenho

- **Páginas** em `docs/guide/`: instalação, primeiro app, designer, eventos, editor, execução e console, e uso sem o Studio.
- **Instalação** inclui compilar o cliente (`scripts/build_client.py`), que faltava no README.
- **Tutorial** monta um projeto como o `examples/hello`, com um campo que cumprimenta o usuário enquanto ele digita.
- **Imagens** são capturas do Studio no tema claro.
- **Verificação:** o tutorial foi executado num projeto novo, dentro e fora do Studio, e `test_guide.py` compara as tabelas de componentes com o registro.

## Fora do escopo

Referência de API, guia de plugins e guia de empacotamento (§19.6, para a 1.0).
