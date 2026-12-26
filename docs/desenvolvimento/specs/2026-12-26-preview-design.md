# Preview (tarefa 11 da 0.4)

Requisitos: RF-010, §7.2. Data: 2026-12-26. Situação: aprovada em 2026-12-26.

## Objetivo

Testar o formulário em vários tamanhos de janela, sem as marcações do designer e sem executar o app.

## Decisões

- **No lugar da área de design.** A paleta, a árvore e o Inspector somem durante o preview, então nenhuma tecla edita o formulário. Uma janela própria pediria sincronização e fechamento próprios.
- **O formulário é o do runtime**, com a classe `Form` montada a partir do documento aberto, sem procurar os métodos.
- **Mudar o tamanho não redesenha.** Só muda a largura e a altura da moldura, e o que foi digitado fica.

## Comportamento

- **Preview** na barra da área de design, ou `Ctrl+P`, entra e sai. Seleção, zoom, posição e undo do designer ficam como estavam. Abrir ou fechar outro formulário sai do preview.
- Cada entrada parte do formulário atual, mesmo sem salvar.
- **Tamanhos:** o do formulário, 800 × 600, 1024 × 768, 1280 × 720, 1366 × 768 e 1920 × 1080; dois campos; três alças na moldura. Valem `min_width`, `min_height` e `resizable`. O formulário não muda. Um tamanho escolhido que não cabe diminui o zoom.
- **Dialog:** só as alças. Dar altura a um diálogo de altura automática o monta de novo, porque o `expand` dos filhos passa a valer, e o que foi digitado se perde.
- Eventos, `on_load`, `default`, `cancel` e `result` não fazem nada. A Table mostra três linhas de exemplo.
- O tema é o mesmo da área de design.
- No preview só valem `Ctrl+P`, `Ctrl+S` e as teclas de zoom.

## Limites, em `docs/pendencias.md`

O menu do Select não acompanha o zoom; ver o desenho e o preview lado a lado.

## Testes

Unidade: formulário vivo sem métodos, tamanhos e limites, documento intacto, zoom do designer restaurado. No Studio real: digitar, marcar, trocar de aba, `Tab`, `Delete` num campo. Por imagem: preview e app executado em três tamanhos.
