# Atualizar o Monaco

O editor de código do Studio é o [Monaco](https://microsoft.github.io/monaco-editor/) (MIT), o editor do VS Code, num WebView2 dentro de uma extensão Flet própria (pacote `pydei-editor`). Este guia diz como ver a versão em uso, como saber se há versão nova, o que conferir antes de atualizar e como atualizar.

## Onde a versão está fixada

Em `packages/pydei-editor/monaco.json`:

```json
{
  "version": "0.58.0",
  "integrity": "sha512-...",
  "tarball": "https://registry.npmjs.org/monaco-editor/-/monaco-editor-0.58.0.tgz"
}
```

- `version`: a versão do pacote `monaco-editor` no npm.
- `integrity`: o hash SHA-512 do arquivo `.tgz`, no formato do npm (`dist.integrity`). O script de build recusa um download que não bata com ele.
- `tarball`: o endereço do arquivo no registro do npm.

Os arquivos do Monaco **não entram no git**. O script `scripts/build_client.py` baixa, confere e extrai o Monaco em `packages/pydei-editor/src/pydei/editor/monaco/`.

## Como ver a versão instalada

- No arquivo `packages/pydei-editor/src/pydei/editor/monaco/VERSION`. Ele é gravado por último na extração: se não existe, ou tem outra versão, o script baixa de novo.
- Com o editor aberto, no console do WebView (DevTools): `monaco.editor.VERSION`.

## Como ver se há versão nova

- Última versão publicada: <https://registry.npmjs.org/monaco-editor/latest> (campo `version`).
- O que mudou: o [CHANGELOG](https://github.com/microsoft/monaco-editor/blob/main/CHANGELOG.md). Procure por "breaking", "AMD", "deprecated" e pelas APIs da lista abaixo.

## Checklist de compatibilidade antes de atualizar

1. **Carregador AMD.** A página do editor (`packages/pydei-editor/src/pydei/editor/web/index.html`) carrega o Monaco por `min/vs/loader.js`. O README da 0.58 avisa que o build AMD está obsoleto e será removido. Abra o `.tgz` novo e confira se `package/min/vs/loader.js` ainda existe. Se sumiu, a página precisa migrar para o build ESM antes de atualizar.
2. **APIs usadas pela página.** Confira no CHANGELOG que nenhuma mudou de nome ou de comportamento:
   - `require.config({ paths: { vs } })` e `require(['vs/editor/editor.main'])`;
   - `monaco.editor.create`, com as opções `language`, `theme`, `automaticLayout`, `fontFamily`, `fontSize`, `accessibilitySupport` e `ariaLabel`;
   - `editor.onDidChangeModelContent` e `model.getVersionId`;
   - `editor.addCommand` (com contexto) e `editor.createContextKey`;
   - `monaco.KeyMod` (`CtrlCmd`, `Shift`, `Alt`) e `monaco.KeyCode` (`KeyA`…`KeyZ`, `Digit0`…`Digit9`, `F1`…`F12`, `LeftArrow`, `RightArrow`, `UpArrow`, `DownArrow`);
   - `monaco.editor.setTheme` (`vs-dark` e `vs`);
   - `editor.updateOptions` (`readOnly`, `ariaLabel`);
   - `editor.setValue`, `model.getValue` e `editor.focus`;
   - as próximas tarefas acrescentam outras (por exemplo `setModelMarkers` e `registerCompletionItemProvider`); mantenha esta lista em dia.
3. **WebView2 Runtime.** Veja se a versão nova exige recursos de navegador mais novos. O WebView2 que vem com o Windows 11 se atualiza sozinho, mas confira a versão mínima citada nas notas da versão.
4. **Lado Flutter.** O Flet fixa o Flutter (Flet 1.1.4 usa Flutter 3.47.9 com Dart 3.13.7). A extensão usa o `webview_flutter_windows` 1.3.2 (BSD-3), com versão exata no `pubspec.yaml`. O Monaco não depende disso, mas uma troca do Flet ou do `webview_flutter_windows` deve ser testada junto com o roteiro abaixo.
5. **Licença e avisos.** Confira se o Monaco continua MIT e leia o `ThirdPartyNotices.txt` novo. Os dois arquivos são extraídos junto com o `vs/`.

## Como atualizar

1. Obtenha o `integrity` da versão nova (troque `<versão>`):

   ```bash
   curl -s https://registry.npmjs.org/monaco-editor/<versão> | python -c "import json,sys;print(json.load(sys.stdin)['dist']['integrity'])"
   ```

2. Em `packages/pydei-editor/monaco.json`, troque `version`, `integrity` e a versão dentro de `tarball`. Troque os três juntos: se o `tarball` não terminar em `-<versão>.tgz`, o script recusa o `monaco.json`; se o hash não bater com o arquivo baixado, o download é recusado. As duas mensagens citam a versão.
3. Rode o script:

   ```bash
   uv run python scripts/build_client.py
   ```

   Ele baixa a versão nova, confere o hash e substitui a pasta do Monaco. O cliente não é recompilado só por causa do Monaco, porque a página e o Monaco são servidos a partir do pacote Python. Para recompilar mesmo assim, use `--force`.
4. Faça o roteiro de teste manual abaixo.
5. Registre a mudança: o commit (`build(editor): update Monaco to X.Y.Z`), o §23.1 dos requisitos se algo da decisão mudar, e `docs/pendencias.md` se algo ficar para depois.

## Roteiro de teste manual

Abra a tela de teste com um arquivo Python:

```bash
uv run python -m pydei.editor.demo examples/hello/src/forms/main_window.py
```

Confira:

- o destaque de sintaxe aparece;
- "Toggle theme" troca o tema do editor entre escuro e claro;
- "Read back" mostra o número de caracteres e se o texto tem CRLF;
- Tab a partir do "Flet field" passa pelos dois botões e entra no editor (o texto digitado vai para o Monaco);
- Ctrl+S dentro do editor mostra "ctrl+s received";
- aumentar e diminuir a janela não deixa faixa com desenho antigo;
- com a rede desligada, o editor abre do mesmo jeito;
- com o Narrador ligado (Ctrl+Win+Enter): ao entrar no editor ele anuncia "Code editor", lê o texto digitado e lê a linha ao navegar com as setas.

## Problemas comuns

- **"PyDEI editor client not built" ou "Monaco editor files missing"** ao abrir o Studio: rode `uv run python scripts/build_client.py`.
- **O `flet build` falha:** confira os pré-requisitos: Visual Studio Build Tools com a carga "Desenvolvimento para desktop com C++" e o Modo de Desenvolvedor do Windows ligado.
- **Mudou o Dart da extensão e o cliente continua antigo:** o script apaga `client/build/site-packages` e `client/build/flutter-packages` antes de compilar, porque o `flet build` reaproveita a extensão antiga. Se compilar à mão, apague essas pastas antes.
