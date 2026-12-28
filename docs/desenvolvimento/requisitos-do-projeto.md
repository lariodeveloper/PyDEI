# PyDEI
## Documento de Requisitos do Projeto

**Versão:** 1.5  
**Status:** Proposta inicial consolidada  
**Nome:** PyDEI  
**Significado:** Python — Desenvolver, Empacotar e Implantar  
**Tipo:** Ambiente de Desenvolvimento Rápido de Aplicações (RAD)  
**Licença:** MIT (ferramentas de desenvolvimento) e MIT-0 (tudo o que é distribuído com as aplicações)  
**Linguagem de desenvolvimento:** Python  
**Tecnologia de interface:** Flet (Studio e Runtime)  
**Destinos pretendidos:** Desktop (escopo atual); Mobile e Web (etapa futura, seção 14)

---

# 1. Identidade e visão do projeto

## 1.1. Nome

O projeto se chama **PyDEI**.

O nome é formado por:

- **Py:** referência à linguagem Python.
- **D:** Desenvolver.
- **E:** Empacotar.
- **I:** Implantar.

O nome representa a proposta de oferecer um ambiente integrado para acompanhar o ciclo de desenvolvimento de aplicações, desde sua criação até a preparação e distribuição dos produtos finais.

A identidade do projeto deverá transmitir produtividade, liberdade tecnológica, simplicidade e capacidade de criação.

## 1.2. Apresentação

O PyDEI será um ambiente de desenvolvimento rápido de aplicações (RAD — Rapid Application Development), open source, desenvolvido em Python.

A proposta é combinar a produtividade do desenvolvimento visual de ferramentas como Delphi com a organização e os recursos de IDEs modernas, como Visual Studio.

O ambiente permitirá que desenvolvedores construam aplicações por meio de uma interface visual, arrastando componentes para formulários, configurando propriedades, definindo eventos e implementando a lógica da aplicação em Python.

O PyDEI deverá oferecer suporte ao desenvolvimento de aplicações desktop e, em uma etapa futura, mobile e web, mantendo uma arquitetura que permita compartilhar modelos, componentes, lógica e estruturas entre diferentes plataformas.

Além do desenvolvimento, o ambiente deverá oferecer recursos para execução, testes, depuração, preparação de builds, empacotamento e implantação das aplicações.

## 1.3. Objetivo principal

Criar uma IDE RAD que permita desenvolver aplicações completas utilizando exclusivamente Python como linguagem de programação das aplicações.

O ambiente deverá oferecer:

- Desenvolvimento visual de interfaces.
- Criação e edição de formulários.
- Componentes reutilizáveis.
- Configuração visual de propriedades.
- Associação de eventos a métodos Python.
- Data Binding.
- Gerenciamento de projetos.
- Editor de código.
- Depuração.
- Execução e visualização de aplicações.
- Preparação e validação de builds.
- Empacotamento e distribuição.
- Ferramentas de implantação.
- Extensão por componentes e plugins.

## 1.4. Público-alvo

- Desenvolvedores Python.
- Desenvolvedores independentes.
- Empresas de desenvolvimento de software.
- Equipes que desenvolvem aplicações internas.
- Desenvolvedores de produtos comerciais.
- Pessoas que desejam criar aplicações sem construir toda a interface manualmente.

## 1.5. Princípios fundamentais

1. **Liberdade:** permitir que qualquer pessoa utilize a ferramenta para qualquer finalidade.
2. **Independência:** não impor dependência permanente da IDE para executar ou manter projetos.
3. **Produtividade:** priorizar desenvolvimento visual e reutilização de componentes.
4. **Extensibilidade:** permitir a criação de componentes, ferramentas e plugins por terceiros.
5. **Portabilidade:** possibilitar a execução em diferentes plataformas.
6. **Interoperabilidade:** manter arquivos de projeto em formatos abertos e documentados.
7. **Separação de responsabilidades:** manter o núcleo independente das tecnologias de interface.
8. **Licenciamento permissivo:** priorizar dependências MIT e outras licenças permissivas compatíveis.
9. **Transparência:** documentar arquitetura, dependências, formatos e decisões técnicas.
10. **Ciclo de desenvolvimento integrado:** facilitar o desenvolvimento, a preparação, o empacotamento e a implantação de aplicações.

## 1.6. Concorrentes e diferencial

| Ferramenta | O que é | O que falta em relação ao PyDEI |
|---|---|---|
| Qt Designer | Designer de telas para Qt | Não é IDE: sem editor, debugger ou empacotamento. Licença LGPL ou GPL. |
| wxFormBuilder / wxGlade | Designers para wxPython | Apenas designer; geram código em vez de formulário declarativo. |
| PAGE, Tkinter Designer, PyUIBuilder, Gluonix | Designers para Tkinter e similares | Apenas designer, visual limitado, sem IDE. |
| Anvil | Aplicações web em Python com designer visual | Focado em web e no serviço hospedado do fornecedor. |
| Flet Studio | IDE no navegador com agente de IA, do time do Flet | Orientado a código, sem designer visual; voltado a protótipos, não substitui o desenvolvimento local. |
| VS Code / PyCharm | IDEs completas | Sem designer visual de interfaces. |

**Diferencial do PyDEI:**

> Única ferramenta que reúne designer visual RAD, IDE completa (editor e debugger) e empacotamento, 100% Python, com licença permissiva, sem atribuição obrigatória nas aplicações (MIT-0) e com projetos que continuam funcionando sem a ferramenta.

**Risco:** assistentes de IA que geram interfaces a partir de descrições competem com designers visuais. O designer mantém vantagem em edição precisa e previsível. A integração de IA ao PyDEI poderá ser avaliada após a versão 1.0, sem compromisso.

---

# 2. Licenciamento e liberdade comercial

## 2.1. Licença do PyDEI

O código-fonte original do PyDEI será distribuído sob licenças permissivas, conforme a parte do projeto:

| Parte | Licença | Motivo |
|---|---|---|
| PyDEI Studio, Designer, SDK e CLI | MIT | Ferramentas usadas no desenvolvimento; não são distribuídas com as aplicações. |
| PyDEI Core, Runtime, renderizadores, componentes oficiais e templates | MIT-0 | São distribuídos com as aplicações geradas. A MIT-0 dispensa a manutenção do aviso de copyright, o que garante a ausência de atribuição obrigatória (seção 2.5). |

Qualquer parte do PyDEI que seja incorporada ou redistribuída com as aplicações geradas deverá ser licenciada sob MIT-0.

As licenças deverão permitir:

- Uso pessoal e comercial.
- Modificação do código-fonte.
- Redistribuição.
- Criação de versões derivadas.
- Integração com produtos proprietários.
- Distribuição de versões modificadas.

## 2.2. Liberdade de licenciamento das aplicações

Este é um requisito fundamental e inegociável do projeto.

O PyDEI não deverá impor restrições sobre o licenciamento dos projetos desenvolvidos com a ferramenta.

Os usuários poderão desenvolver aplicações sob qualquer licença de sua escolha, incluindo:

- MIT.
- Apache-2.0.
- BSD.
- GPL.
- LGPL.
- AGPL.
- Licenças proprietárias.
- Licenças comerciais personalizadas.

A escolha da licença deverá respeitar as obrigações das bibliotecas e dos componentes efetivamente incorporados ou redistribuídos com cada aplicação.

## 2.3. Ausência de obrigações comerciais

Os usuários não deverão precisar:

- Pagar royalties.
- Comprar uma licença comercial do PyDEI.
- Pagar por desenvolvedor.
- Pagar por aplicação criada.
- Pagar por quantidade de instalações.
- Solicitar autorização para comercializar aplicações.
- Divulgar que utilizaram o PyDEI.
- Incluir logotipo ou identificação do PyDEI nos produtos.
- Publicar o código-fonte de suas aplicações simplesmente por terem sido desenvolvidas com a ferramenta.

Não deverá existir limitação artificial de funcionalidades entre uma edição gratuita e uma edição comercial do PyDEI.

## 2.4. Independência entre a ferramenta e os produtos gerados

O código gerado deverá pertencer aos respectivos autores, respeitadas as licenças de terceiros cujos componentes sejam incorporados.

O PyDEI não deverá reivindicar direitos autorais sobre as aplicações simplesmente pelo uso da ferramenta.

Sempre que possível, os projetos gerados deverão poder ser executados, modificados, compilados, empacotados e mantidos independentemente da IDE.

O usuário deverá poder continuar desenvolvendo seu projeto com um editor Python convencional, sem depender do PyDEI Studio.

## 2.5. Ausência de atribuição obrigatória

O PyDEI não deverá inserir automaticamente nos projetos gerados:

- Copyright do PyDEI.
- Licença do PyDEI.
- Logotipo do PyDEI.
- Tela de abertura identificando o PyDEI.
- Mensagens de atribuição.
- Referências publicitárias.
- Identificadores visuais obrigatórios.

A atribuição voluntária poderá ser oferecida como opção, nunca como exigência.

Essa ausência de atribuição se aplica ao PyDEI. Dependências de terceiros distribuídas com as aplicações, como o Flet (Apache-2.0) e o Flutter (BSD), possuem obrigações próprias, normalmente a inclusão do texto de suas licenças. O processo de build deverá gerar automaticamente o arquivo de licenças de terceiros exigido por essas dependências, sem incluir nele qualquer exigência relativa ao PyDEI.

## 2.6. Política de dependências

A preferência será por dependências com licenças permissivas.

Ordem de preferência:

1. MIT.
2. BSD.
3. Apache-2.0.
4. PSF e outras licenças permissivas compatíveis.

Dependências LGPL poderão ser avaliadas quando houver justificativa técnica e condições de cumprimento de suas obrigações.

Exceção aprovada: o `pydevd` (EPL-1.0), que vem dentro do debugpy (MIT). Ele é usado só no Studio, sem alterações, e nunca vai junto com as aplicações geradas. O Studio distribuído deverá incluir o texto da licença e indicar onde está o código-fonte.

Dependências GPL deverão ser evitadas nas partes distribuídas com aplicações geradas, salvo quando houver uma exceção ou arquitetura de distribuição juridicamente compatível e previamente aprovada.

Todas as dependências diretas e transitivas deverão ser auditadas.

O PyDEI deverá manter:

- `LICENSE`.
- `THIRD_PARTY_LICENSES.md`.
- `NOTICE`, quando aplicável.
- Registro de dependências e respectivas licenças.
- Processo de auditoria de licenciamento em cada release.

---

# 3. Arquitetura geral do produto

O projeto deverá ser organizado em três produtos principais, complementados por uma ferramenta de linha de comando.

## 3.1. PyDEI Studio

Será a IDE responsável pela experiência de desenvolvimento.

Responsabilidades:

- Criar e abrir projetos.
- Gerenciar arquivos.
- Oferecer designer visual.
- Disponibilizar paleta de componentes.
- Exibir árvore de componentes.
- Disponibilizar Object Inspector.
- Editar código Python.
- Configurar eventos e bindings.
- Executar aplicações.
- Depurar aplicações.
- Gerenciar plugins e extensões.
- Preparar configurações de build.
- Acompanhar processos de empacotamento.
- Facilitar a implantação das aplicações.

## 3.2. PyDEI Runtime

Será o ambiente de execução das aplicações criadas.

Responsabilidades:

- Interpretar formulários declarativos.
- Instanciar componentes.
- Gerenciar propriedades.
- Organizar layouts.
- Executar eventos.
- Atualizar bindings.
- Integrar interface e lógica Python.
- Oferecer suporte aos diferentes destinos de execução.

O Runtime deverá ser independente da IDE.

## 3.3. PyDEI SDK

Será o conjunto de ferramentas para desenvolvedores e criadores de extensões.

Responsabilidades:

- Disponibilizar APIs públicas.
- Permitir criação de componentes.
- Permitir criação de plugins.
- Disponibilizar ferramentas de linha de comando.
- Oferecer templates.
- Fornecer documentação técnica.
- Facilitar integração com ferramentas externas.

## 3.4. PyDEI CLI

Será a interface de linha de comando para automatizar operações do ecossistema.

Responsabilidades previstas:

- Criar projetos.
- Validar projetos e formulários.
- Executar aplicações.
- Executar testes.
- Preparar builds.
- Empacotar aplicações.
- Gerenciar configurações.
- Executar tarefas de implantação.
- Integrar o PyDEI a pipelines de CI/CD.

A CLI deverá permitir operações sem a necessidade de abrir o PyDEI Studio.

---

# 4. Tecnologias e diretrizes técnicas

## 4.1. Linguagem

Python será a linguagem de desenvolvimento do PyDEI e das aplicações criadas com ele.

Não deverá ser necessário utilizar outra linguagem de programação para implementar a lógica das aplicações.

Tecnologias auxiliares poderão ser utilizadas internamente, mas não deverão obrigar o usuário a desenvolver a lógica da aplicação em outra linguagem.

Versões de Python:

- **Python embutido no Studio:** 3.14.
- **Projetos:** Python 3.12 ou superior, acompanhando as versões suportadas pelo Flet (atualmente 3.12 a 3.14).
- Quando o Flet passar a suportar uma nova versão do Python, o PyDEI também passará a suportá-la.

## 4.2. Tecnologia de interface

O PyDEI utilizará **Flet** (licença Apache-2.0, baseado em Flutter, licença BSD) tanto no **PyDEI Studio** quanto no **PyDEI Runtime**.

Motivos da escolha:

- Um único framework cobre desktop, mobile e web, permitindo a expansão futura para mobile e web sem trocar de tecnologia (seção 14).
- O designer visual renderiza os formulários com a mesma tecnologia que os executa, garantindo fidelidade entre design e execução.
- Editor de código oficial (`flet-code-editor`, Apache-2.0) com destaque de sintaxe, autocomplete e diagnósticos na margem.
- Sistema de temas completo, necessário para a customização visual do Studio.
- Licenças permissivas, compatíveis com a seção 2.

Alternativas avaliadas e descartadas: PySide6 e PyQt6 (licenciamento), wxPython e Kivy (sem suporte a web; o Kivy foi comparado ao Flet em protótipo, com resultado inferior no editor de código), Toga, Tkinter e Dear PyGui (maturidade ou ausência de recursos de IDE), Slint (atribuição obrigatória).

O Flet será utilizado no protótipo para validar:

- Construção da interface do Studio.
- Área de design visual.
- Drag and drop.
- Seleção de componentes.
- Redimensionamento.
- Renderização de componentes.
- Interação entre designer e modelo declarativo.
- Execução de formulários.
- Viabilidade da experiência RAD.

A utilização do Flet não deverá obrigar o Core a depender dele.

O núcleo do projeto deverá continuar independente da interface gráfica, permitindo substituir o renderizador caso o Flet deixe de atender ao projeto.

A versão do Flet deverá ser fixada, e suas atualizações deverão ser planejadas e testadas.

## 4.3. Distribuição do Studio

O PyDEI Studio será uma aplicação desktop instalável em Windows, Linux e macOS, nessa ordem de suporte (seção 21.5). A versão 1.0 será lançada para Windows.

A instalação deverá ser amigável:

- Instaladores nativos para cada sistema operacional.
- Python e todas as dependências do Studio embutidos no instalador.
- Nenhuma exigência de Python, compilador ou `pip` instalados na máquina do usuário.

O Studio deverá executar e depurar os projetos com o interpretador Python do próprio projeto, separado do Python embutido no Studio.

## 4.4. Tecnologias auxiliares previstas

| Responsabilidade | Tecnologia preferencial |
|---|---|
| Interface do Studio e do Runtime | Flet |
| Editor de código do Studio | flet-code-editor (base inicial) |
| Modelos e validação | `dataclasses` da biblioteca padrão |
| Formato declarativo | JSON |
| Inteligência de código no Studio (autocomplete, navegação, diagnósticos) | python-lsp-server (pylsp), com Jedi e pyflakes |
| Verificação de tipos no Studio | mypy, opcional, via plugin do pylsp |
| Formatação de código no Studio | Plugins de formatação do pylsp |
| Edição automática de código preservando formatação | parso |
| Depuração | debugpy |
| Gerenciamento de dependências | uv |
| Testes | pytest |
| Lint e formatação do código do próprio PyDEI | Ruff |
| Documentação | MkDocs 1.6 com o tema Material 9.x, versões fixadas; configuração restrita ao que o Zensical também aceita |
| Empacotamento | Ferramentas compatíveis com as licenças adotadas |

As tecnologias definitivas de empacotamento deverão ser avaliadas durante o desenvolvimento, considerando inicialmente o `flet build`.

As ferramentas de análise de código embutidas no Studio deverão ser escritas em Python puro e não poderão exigir Node.js ou outros runtimes externos. Por esse motivo, o Pyright foi descartado.

O Ruff, por ser uma ferramenta de desenvolvimento do próprio PyDEI, não é embutido no Studio e não está sujeito a essa regra.

## 4.5. Independência do Core

O Core não deverá importar diretamente:

- Kivy.
- Tkinter.
- CustomTkinter.
- NiceGUI.
- Flet.
- PySide6.
- Outros frameworks de interface.

O Core deverá definir contratos e interfaces abstratas para que diferentes tecnologias possam implementar a renderização.

---

# 5. Sistema de projetos

## 5.1. Criação de projetos

O PyDEI deverá permitir criar projetos por meio de um assistente.

O usuário deverá informar:

- Nome do projeto.
- Diretório.
- Tipo de aplicação.
- Plataforma ou destino inicial.
- Template.
- Versão mínima do Python.
- Dependências iniciais.

Na 0.4, o assistente é a tela New Project (§23.1): a pessoa escolhe entre o projeto padrão, o em branco e o customizado, marca se quer usar o Git e indica a pasta, que dá o nome ao projeto. A versão do Python é trocada depois, na barra de ferramentas.

## 5.2. Estrutura dos projetos

A estrutura deverá ser organizada, legível e editável fora da IDE.

Estrutura gerada pelo template "Desktop App":

```text
my_project/
├── pyproject.toml              # metadados, dependências e seção [tool.pydei]
├── uv.lock                     # versões exatas das dependências
├── .gitignore
├── README.md
├── src/
│   ├── main.py                 # ponto de entrada
│   ├── assets/                 # imagens, ícones, fontes e demais recursos
│   ├── forms/
│   │   ├── main_window.pydeiform
│   │   ├── main_window.py
│   │   └── main_window_ui.py   # gerado pelo PyDEI
│   ├── components/             # partes de tela reaproveitáveis
│   ├── db/                     # conexão, models/ (um arquivo por tabela) e migrations/
│   ├── reports/                # PDFs e planilhas
│   └── services/               # regras do negócio e APIs
└── tests/
```

Regras:

- **Configuração do projeto:** fica na seção `[tool.pydei]` do `pyproject.toml`. Não existirá um arquivo de projeto separado. Nome, versão e versão do Python são lidos das seções padrão do `pyproject.toml`, sem duplicação.
- **Dependências:** declaradas no `pyproject.toml` e fixadas no `uv.lock`. Não haverá `requirements.txt`.
- **`src/main.py` e `src/assets/`:** seguem a convenção do `flet build`, permitindo o empacotamento sem configuração adicional.
- **`components/`, `db/`, `reports/` e `services/`:** são apenas sugestões do template. O Studio não deverá exigir essas pastas nem qualquer outra organização de código do usuário.
- **Formulários:** podem ficar em qualquer pasta. `forms/` é apenas o padrão do template.
- **Abertura de projetos:** o Studio abre um projeto a partir da pasta que contém um `pyproject.toml` com a seção `[tool.pydei]`.

Exemplo de configuração:

```toml
[tool.pydei]
main_form = "src/forms/main_window.pydeiform"

[[tool.pydei.run]]          # uma configuração de execução (seção 13.1)
name = "Demo data"
args = "--demo 5"
local_env = ["API_KEY"]     # o valor fica fora do projeto
```

## 5.3. Separação entre interface e lógica

Cada formulário é composto por três arquivos, lado a lado na mesma pasta e com o mesmo nome base:

| Arquivo | Conteúdo | Quem edita |
|---|---|---|
| `main_window.pydeiform` | Definição visual do formulário (JSON). | O designer, ou o usuário fora do Studio. |
| `main_window_ui.py` | Classe base gerada (`MainWindowUI`), com um atributo tipado para cada componente. | Somente o PyDEI. Nunca deve ser editado manualmente. |
| `main_window.py` | Classe do usuário (`MainWindow`), herdando da classe gerada, com a lógica e os métodos de evento. | O usuário. O PyDEI apenas acrescenta métodos de evento e, com confirmação, troca nomes de componentes e métodos. |

Exemplo:

```python
# main_window_ui.py: gerado pelo PyDEI a partir de main_window.pydeiform. Não editar.
class MainWindowUI(Form):
    button1: Button
    label1: Label
```

```python
# main_window.py: código do usuário.
class MainWindow(MainWindowUI):
    def on_button1_click(self, event):
        self.label1.value = "Clicked"
```

O arquivo gerado existe para que o autocomplete, a verificação de tipos e a leitura do código fora do Studio reconheçam os componentes do formulário.

Requisitos:

- A ligação entre os três arquivos é feita por convenção: mesma pasta e mesmo nome base.
- O `_ui.py` deverá ser regenerado pelo Studio sempre que o formulário for salvo, e também pelos comandos `pydei run` e `pydei build`, para que nunca fique desatualizado em relação a um `.pydeiform` editado fora do Studio.
- A geração do `_ui.py` deverá ser determinística.
- A árvore de projeto do Studio deverá exibir os três arquivos agrupados sob o formulário.

A IDE não deverá sobrescrever código Python escrito manualmente ao modificar o formulário visual.

Toda edição automática de código Python feita pela IDE (criação de métodos de evento, renomeação de componentes, entre outras) deverá preservar integralmente a formatação, os comentários, as linhas em branco e a ordem do código existente. Apenas o trecho inserido ou alterado poderá mudar.

Essa garantia deverá ser verificada por testes automatizados de ida e volta: ler o arquivo, aplicar a edição e comparar o resultado com o esperado, linha a linha.

## 5.4. Portabilidade

O projeto deverá ser aberto e editável sem a necessidade de utilizar exclusivamente o PyDEI Studio.

Os arquivos deverão ser documentados e possuir estruturas compreensíveis por ferramentas externas.

---

# 6. Formato declarativo de interfaces

## 6.1. Formato `.pydeiform`

O PyDEI deverá possuir um formato próprio para representar formulários e componentes.

O formato será baseado em JSON, com extensão `.pydeiform`.

O PyDEI deverá publicar um JSON Schema do formato, versionado junto com ele, para que editores externos (como VS Code e PyCharm) possam validar e completar arquivos `.pydeiform` fora do Studio.

## 6.2. Requisitos do formato

O formato deverá suportar:

- Identificação do formulário.
- Nome e tipo dos componentes.
- Identificadores UUID estáveis.
- Hierarquia de componentes.
- Propriedades.
- Layouts.
- Eventos.
- Data Bindings.
- Restrições de tamanho.
- Metadados.
- Versão do esquema.
- Referências a recursos externos.

## 6.3. Versionamento

O formato deverá possuir versionamento explícito.

A IDE deverá conseguir:

- Identificar versões antigas.
- Validar arquivos.
- Migrar versões compatíveis.
- Informar incompatibilidades.
- Preservar dados desconhecidos quando possível.

## 6.4. Serialização

A serialização deverá ser determinística sempre que possível.

O objetivo é facilitar:

- Controle de versão.
- Comparação de alterações.
- Revisão de código.
- Merge entre branches.
- Automação.
- Edição externa.

---

# 7. Designer visual

## 7.1. Objetivo

O designer visual deverá permitir a construção de interfaces sem exigir que o desenvolvedor escreva manualmente todo o código de interface.

A experiência deverá ser inspirada na produtividade do designer de formulários do Delphi, porém baseada em layouts responsivos (seção 9).

## 7.2. Área de design

O designer trabalhará com layouts responsivos como padrão. Os componentes são posicionados dentro de containers de layout, e não por coordenadas.

O designer deverá oferecer:

- Área de edição com visualização do formulário.
- Arrastar componentes da paleta para dentro de um container.
- Indicador visual de inserção, mostrando em qual container e em qual posição o componente será inserido.
- Reordenação de componentes dentro de um container por arrastar e soltar.
- Movimentação de componentes entre containers.
- Seleção de componentes, inclusive seleção múltipla.
- Ajuste de tamanho por regras de layout (tamanho fixo, expansão, mínimo e máximo), editáveis pelo designer e pelo Object Inspector.
- Alinhamento e espaçamento configurados no container.
- Destaque visual dos limites e do espaçamento dos containers.
- Envolver componentes selecionados em um novo container (por exemplo, agrupar em uma Row).
- Copy/paste.
- Undo/redo.
- Preview do formulário em diferentes tamanhos de janela.

## 7.3. Posicionamento absoluto

O posicionamento por coordenadas será permitido apenas dentro de um container específico (`Canvas`), para casos como desenhos, diagramas e telas de layout fixo.

Dentro do `Canvas`, o designer deverá oferecer:

- Movimentação livre.
- Redimensionamento por alças.
- Grade visual e snap-to-grid.
- Guias de alinhamento.

## 7.4. Paleta de componentes

A paleta deverá agrupar componentes por categorias.

Categorias iniciais:

- Containers.
- Layouts.
- Basic Controls (inclui botões e campos de texto).
- Data Controls.
- Navigation.
- Display.
- Dialogs.
- Menus.

A inclusão de novos componentes deverá permitir registro automático na paleta.

A paleta mostra cada componente com ícone e nome, tem busca por componente ou categoria, e as categorias são recolhíveis.

## 7.5. Árvore de componentes

A IDE deverá disponibilizar uma árvore hierárquica dos componentes do formulário.

O usuário deverá conseguir:

- Selecionar componentes pela árvore.
- Renomear componentes.
- Reorganizar a hierarquia quando permitido.
- Expandir e recolher containers.
- Excluir componentes.
- Visualizar relações entre elementos.

## 7.6. Object Inspector

O Object Inspector deverá permitir editar as características do componente selecionado.

As propriedades são separadas em categorias recolhíveis. As alteradas ficam em destaque e podem voltar ao valor padrão.

Abas previstas:

**Properties**

- Propriedades visuais.
- Dimensões.
- Cores.
- Tipografia.
- Estado.
- Layout.
- Comportamento.

**Events**

- Eventos disponíveis.
- Associação de métodos Python.
- Criação de métodos associados a eventos.

**Bindings**

- Origem dos dados.
- Propriedade vinculada.
- Conversores.
- Validação.
- Atualização.

---

# 8. Sistema de componentes

## 8.1. Componentes oficiais

O PyDEI deverá disponibilizar componentes reutilizáveis.

Componentes iniciais previstos:

**Containers**

- Form.
- Panel.
- Frame.
- ScrollView.
- TabView.

**Layout**

- Column.
- Row.
- Grid.
- Stack.
- Wrap.
- Expanded.
- Canvas (posicionamento absoluto, seção 7.3).

**Controles**

- Label.
- Button.
- TextField.
- TextArea.
- CheckBox.
- RadioButton.
- Switch.
- Select.
- ComboBox.

**Exibição de dados**

- Table.
- DataGrid.
- ListView.
- TreeView.

**Outros**

- Image.
- ProgressBar.
- Slider.
- Menu.
- Dialog.
- DatePicker.

A lista inicial deverá ser priorizada de acordo com o protótipo.

## 8.2. Metadados

Cada componente deverá informar:

- Identificador.
- Nome.
- Categoria.
- Descrição.
- Propriedades.
- Tipos de propriedades.
- Valores padrão.
- Eventos.
- Restrições.
- Containers compatíveis.
- Compatibilidade dos renderizadores.

## 8.3. Extensibilidade

Deverá ser possível criar componentes de terceiros.

Um componente deverá poder fornecer:

- Implementação.
- Metadados.
- Editor de propriedades.
- Eventos.
- Regras de validação.
- Adaptadores de renderização.

---

# 9. Layout e responsividade

Layouts responsivos serão o padrão do PyDEI. Todo formulário novo começa com um container de layout, e os componentes são organizados por containers, não por coordenadas.

Layouts previstos:

- Column.
- Row.
- Grid.
- Stack.
- Wrap.
- Expanded.

O posicionamento absoluto ficará restrito ao container `Canvas` (seção 7.3). No `Stack`, um filho pode definir a distância até as bordas (`left`, `top`, `right`, `bottom`), para sobrepor componentes.

O formato `.pydeiform` deverá representar o layout pela hierarquia de containers e por propriedades de layout (alinhamento, espaçamento, expansão, tamanhos mínimo e máximo). Coordenadas só deverão aparecer em componentes filhos de um `Canvas`, e distâncias até as bordas nos de um `Stack`.

O mesmo formulário deverá preservar, sempre que possível, sua organização em diferentes resoluções.

Os renderizadores deverão informar quais recursos de layout suportam.

---

# 10. Eventos e lógica Python

## 10.1. Sistema de eventos

Os componentes deverão possuir eventos documentados e tipados.

Exemplos:

- on_click.
- on_change.
- on_submit.
- on_select.
- on_focus.
- on_blur.
- on_load.
- on_close.

## 10.2. Associação de eventos

O usuário deverá poder associar eventos a métodos Python pelo Object Inspector.

Exemplo:

```python
class MainWindow(MainWindowUI):
    def on_button_click(self, event):
        print("Botão pressionado")
```

O designer deverá permitir criar métodos automaticamente, sem sobrescrever métodos existentes e preservando a formatação e os comentários do arquivo (seção 5.3).

## 10.3. Eventos síncronos e assíncronos

Os métodos de evento poderão ser síncronos (`def`) ou assíncronos (`async def`), à escolha do desenvolvedor.

```python
class MainWindow(MainWindowUI):
    def on_button_click(self, event):
        self.label.value = "Clicado"

    async def on_save_click(self, event):
        await self.service.save()
```

Requisitos:

- O Runtime deverá detectar o tipo do método e executá-lo corretamente.
- Métodos assíncronos deverão rodar no loop de eventos do Runtime, sem bloquear a interface.
- Métodos síncronos demorados não deverão congelar a interface: o Runtime deverá executá-los fora do loop principal, ou oferecer um mecanismo documentado para isso.
- O Studio deverá permitir escolher, ao criar um método de evento, se ele será síncrono ou assíncrono.
- Exceções em eventos, síncronos ou assíncronos, deverão ser capturadas e exibidas com o rastreamento completo, sem derrubar a aplicação durante o desenvolvimento.
- O debugger deverá suportar breakpoints e execução passo a passo nos dois tipos de método.

## 10.4. Independência da interface

A lógica de negócio não deverá depender diretamente da implementação visual de um renderizador.

Sempre que possível, os métodos deverão trabalhar com modelos, serviços e contratos definidos pelo projeto.

---

# 11. Data Binding

O PyDEI deverá oferecer um sistema de ligação entre componentes visuais e dados.

Recursos previstos:

- Binding unidirecional.
- Binding bidirecional.
- Atualização automática.
- Validação.
- Conversão de tipos.
- Modelos Python.
- Integração com Pydantic.
- DataSource.
- Integração com tabelas e listas.

Exemplo conceitual:

```python
from pydantic import BaseModel


class Usuario(BaseModel):
    nome: str
    email: str


usuario = Usuario(
    nome="Maria",
    email="maria@example.com",
)
```

O formulário poderá associar campos visuais às propriedades do modelo.

---

# 12. Editor de código

O PyDEI deverá possuir um editor de código Python integrado.

Recursos previstos:

- Syntax highlighting.
- Autocomplete.
- Identação automática.
- Navegação por símbolos.
- Busca e substituição.
- Diagnósticos.
- Formatação.
- Documentação contextual.
- Integração com o sistema de eventos.
- Integração com o debugger.

A inteligência de código será baseada em Language Server Protocol, usando o python-lsp-server (pylsp) com Jedi e pyflakes, ferramentas escritas em Python puro (seção 4.4).

O language server deverá rodar em processo separado do Studio e usar o interpretador e o ambiente virtual do projeto, para que o autocomplete reconheça as dependências instaladas no projeto.

---

# 13. Execução e depuração

## 13.1. Execução

O usuário deverá poder executar o projeto diretamente pela IDE.

A execução deverá permitir:

- Visualizar erros.
- Acompanhar logs.
- Encerrar processos.
- Reiniciar aplicações.
- Selecionar configurações de execução.

## 13.2. Depuração

O PyDEI deverá oferecer:

- Breakpoints.
- Step over.
- Step into.
- Step out.
- Inspeção de variáveis.
- Call stack.
- Tratamento de exceções.
- Integração com debugpy.

---

# 14. Destinos das aplicações

## 14.1. Objetivo

O PyDEI permitirá desenvolver aplicações para desktop (Windows, macOS e Linux), mobile (Android e iOS) e web, em etapas:

| Etapa | Destino | Situação |
|---|---|---|
| 1 | Desktop (Windows, macOS e Linux) | Foco atual. Todo o escopo deste documento até a consolidação do desktop. |
| 2 | Mobile (Android e iOS) e web | Planejado para depois da consolidação do desktop. Fora do escopo atual. |

O desktop será considerado consolidado quando a versão 1.0 do PyDEI para desktop for lançada e estiver estável.

Enquanto mobile e web estiverem fora do escopo, a arquitetura não deverá impedir sua adição futura:

- O Core e o formato `.pydeiform` não deverão conter conceitos exclusivos de desktop.
- Os componentes deverão declarar compatibilidade por destino desde o início, mesmo que apenas o desktop seja suportado.
- Os layouts responsivos (seção 9) já preparam os formulários para telas de tamanhos diferentes.

A arquitetura deverá compartilhar o Core, o formato `.pydeiform`, os modelos e a lógica Python sempre que houver compatibilidade entre os destinos.

## 14.2. Renderizadores

A arquitetura deverá permitir múltiplos renderizadores.

Cada renderizador deverá implementar os contratos definidos pelo Core.

O renderizador oficial será baseado em Flet. Na etapa 1 ele atenderá o desktop. O Flet também suporta mobile e web, o que permitirá a etapa 2 sem trocar de tecnologia.

Renderizadores adicionais poderão ser fornecidos por plugins.

## 14.3. Compatibilidade

Os componentes deverão declarar sua compatibilidade com cada destino.

A IDE deverá informar quando determinado recurso não puder ser executado em uma plataforma.

Não deverá haver promessa de compatibilidade universal quando um componente depender de recursos específicos de um sistema.

---

# 15. Plugins e extensões

## 15.1. Sistema de plugins

O PyDEI deverá permitir extensões de terceiros.

Os plugins poderão adicionar:

- Componentes.
- Renderizadores.
- Templates.
- Ferramentas.
- Editores.
- Integrações.
- Comandos.
- Recursos ao designer.

## 15.2. Distribuição

A descoberta de plugins deverá utilizar mecanismos padronizados do ecossistema Python, preferencialmente entry points.

## 15.3. Compatibilidade

Os plugins deverão declarar:

- Nome.
- Versão.
- Versão mínima do PyDEI.
- Dependências.
- Componentes registrados.
- Capacidades oferecidas.

## 15.4. Segurança

Plugins Python executam código e, portanto, devem ser tratados como código potencialmente não confiável.

O PyDEI deverá:

- Informar os riscos de instalação.
- Identificar a origem dos plugins.
- Permitir desativação.
- Evitar executar plugins desconhecidos automaticamente.
- Prever isolamento para extensões não confiáveis.

---

# 16. Segurança

O projeto deverá adotar boas práticas de segurança.

## 16.1. Modo de confiança do projeto

Abrir um projeto não deverá executar nenhum código dele, nem de suas dependências.

Ao abrir um projeto pela primeira vez, o Studio deverá perguntar se o usuário confia nele.

**Projeto não confiável (modo restrito):**

- Os arquivos podem ser visualizados e editados.
- O designer exibe componentes de terceiros e componentes do próprio projeto como caixas genéricas, sem importar seu código.
- Não são executados: a aplicação, os testes, o debugger, os plugins do projeto, scripts de build nem tarefas automáticas.
- O language server não carrega plugins nem código do projeto que possa executar instruções.
- Uma faixa visível informa que o projeto está em modo restrito e permite confiar nele.

**Projeto confiável:**

- Todos os recursos ficam disponíveis.

A confiança deverá ser registrada por pasta, fora do projeto (nas configurações do usuário), para que um projeto não possa se declarar confiável por conta própria.

O usuário deverá poder revogar a confiança a qualquer momento.

Projetos criados pelo próprio usuário no Studio deverão ser considerados confiáveis automaticamente.

## 16.2. Requisitos gerais

- Validar arquivos `.pydeiform`.
- Aplicar o modo de confiança do projeto (seção 16.1).
- Tratar plugins como código executável.
- Evitar exposição desnecessária de segredos.
- Proteger processos de build.
- Controlar dependências.
- Auditar vulnerabilidades.
- Não executar código de terceiros em servidores compartilhados sem isolamento adequado.

Projetos web que executem código de usuários deverão possuir isolamento de processos ou containers, limites de recursos e controles de permissões.

## 16.3. Privacidade e atualizações

- **Telemetria:** o PyDEI não coletará nem enviará dados de uso.
- **Relatório de erros:** o Studio gerará relatórios de erro localmente. O usuário decide se os anexa a um issue no repositório do projeto. Nada é enviado automaticamente.
- **Atualizações:** o Studio verificará se há uma nova versão nos releases do repositório e apenas avisará o usuário. Nada é baixado ou instalado automaticamente. A verificação poderá ser desativada nas configurações.

---

# 17. Build, empacotamento e implantação

## 17.1. Objetivo

O PyDEI deverá permitir preparar, validar, empacotar e distribuir aplicações desenvolvidas no ambiente.

A ferramenta deverá oferecer um fluxo integrado desde a configuração do projeto até a geração dos artefatos de distribuição e sua implantação nos ambientes de destino.

## 17.2. Destinos previstos

Etapa 1 (escopo atual):

- Aplicações desktop para Windows, macOS e Linux.
- Pacotes instaláveis.
- Executáveis independentes, quando tecnicamente viável.

Etapa 2 (futuro, seção 14.1):

- Aplicações mobile (Android e iOS).
- Aplicações web.

## 17.3. Processo de build

O processo de build deverá:

- Resolver dependências.
- Validar configurações.
- Validar compatibilidade dos componentes.
- Preparar recursos.
- Executar verificações necessárias.
- Gerar artefatos.
- Informar erros.
- Preservar a licença escolhida pelo desenvolvedor.
- Não inserir atribuição obrigatória ao PyDEI.

O processo deverá ser reproduzível sempre que possível, permitindo identificar as versões das ferramentas e dependências utilizadas.

## 17.4. Empacotamento

O PyDEI deverá oferecer mecanismos para configurar e executar o empacotamento das aplicações.

O usuário deverá poder configurar:

- Nome da aplicação.
- Ícone.
- Versão.
- Metadados.
- Identidade visual.
- Arquivos e recursos incluídos.
- Dependências distribuídas.
- Plataforma de destino.
- Tipo de pacote ou instalador.

## 17.5. Implantação

O PyDEI deverá permitir preparar e executar processos de implantação conforme o destino da aplicação.

As estratégias poderão incluir:

- Distribuição de pacotes desktop.
- Publicação de aplicações web (etapa 2).
- Implantação em servidores.
- Integração com serviços de hospedagem.
- Integração com pipelines de CI/CD.

A implantação deverá ser extensível por ferramentas e plugins, sem obrigar o usuário a utilizar um provedor específico.

## 17.6. Independência e licenciamento

As ferramentas de build, empacotamento e implantação deverão ser avaliadas considerando suas licenças e as licenças das bibliotecas distribuídas.

Os artefatos gerados não deverão exigir a presença do PyDEI Studio para funcionar.

---

# 18. Organização do repositório

O projeto deverá ser organizado em pacotes independentes.

Estrutura proposta:

```text
pydei/
├── packages/
│   ├── pydei-core/
│   ├── pydei-runtime/
│   ├── pydei-components/
│   ├── pydei-renderer-flet/
│   ├── pydei-designer/
│   ├── pydei-studio/
│   ├── pydei-sdk/
│   └── pydei-cli/
├── docs/
│   ├── arquitetura/
│   ├── requisitos/
│   ├── desenvolvimento/
│   └── api/
├── examples/
├── templates/
├── tests/
├── LICENSE
├── THIRD_PARTY_LICENSES.md
├── NOTICE
├── SECURITY.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
└── README.md
```

A organização poderá ser ajustada durante a implementação.

A separação dos pacotes deverá permitir que o Core seja utilizado sem instalar a IDE completa.

Cada pacote em `packages/` deverá possuir seu próprio arquivo `LICENSE` (MIT ou MIT-0, conforme a seção 2.1), e a licença também deverá ser declarada no `pyproject.toml` de cada pacote.

---

# 19. Requisitos não funcionais

## 19.1. Manutenibilidade

O código deverá ser modular, documentado e testável.

## 19.2. Extensibilidade

Novos componentes, renderizadores e plugins deverão ser adicionados sem exigir alterações no núcleo sempre que possível.

## 19.3. Portabilidade

O PyDEI Studio deverá funcionar em Windows, Linux e macOS, com suporte adicionado nessa ordem (seção 21.5).

As aplicações geradas deverão poder ser executadas em Windows, Linux e macOS, seguindo a mesma ordem. Android, iOS e navegadores web serão suportados na etapa 2 (seção 14.1). Em todos os casos, respeitando as limitações das bibliotecas e dos renderizadores.

## 19.4. Desempenho

A IDE deverá oferecer uma experiência fluida durante edição, movimentação e seleção de componentes.

O runtime deverá evitar reconstruções desnecessárias da interface.

Metas iniciais, a serem calibradas na versão 0.1, medidas em uma máquina de referência (Windows 11, 4 núcleos, 8 GB de RAM, SSD):

| Métrica | Meta |
|---|---|
| Abertura do Studio (sem cache) | ≤ 5 s |
| Abertura de projeto com 20 formulários | ≤ 3 s |
| Resposta ao arrastar no designer, em formulário com 200 componentes | ≤ 50 ms por atualização |
| Autocomplete | ≤ 500 ms em 95% das solicitações |
| Diagnósticos após o fim da digitação | ≤ 1 s |
| Executar a aplicação até a janela aparecer | ≤ 5 s |
| Memória do Studio ocioso com um projeto aberto | ≤ 500 MB |
| Tamanho do instalador do Studio | ≤ 250 MB |
| Tamanho do instalador de uma aplicação mínima | ≤ 100 MB |

As metas deverão ser verificadas por testes de performance automatizados.

## 19.5. Qualidade

O projeto deverá possuir:

- Testes unitários.
- Testes de integração.
- Testes de compatibilidade entre renderizadores.
- Testes visuais.
- Testes E2E.
- Testes de segurança.
- Testes de performance.

A meta será 100% de cobertura de linhas e branches nos módulos críticos, sem utilizar cobertura como substituto para avaliação da qualidade dos testes.

## 19.6. Documentação

A documentação deverá incluir:

- Guia de instalação.
- Guia de utilização.
- Guia de criação de projetos.
- Referência de componentes.
- Referência de API.
- Guia de criação de plugins.
- Documentação de arquitetura.
- Guia de contribuição.
- Política de licenciamento.
- Guia de build e empacotamento.
- Guia de implantação.

## 19.7. Acessibilidade

O Flet expõe os recursos de acessibilidade do Flutter. No Windows, os leitores de tela NVDA e JAWS são suportados.

**PyDEI Studio:**

- Todas as funções deverão ser operáveis pelo teclado, inclusive o designer, com atalhos para mover e reordenar componentes como alternativa a arrastar.
- Todos os controles deverão possuir rótulos acessíveis.
- Tema de alto contraste.
- Zoom da interface.

**Aplicações geradas:**

- O Object Inspector deverá expor uma propriedade de rótulo acessível (`semantics_label`) nos componentes que a suportam.

---

# 20. Escopo do protótipo inicial

## 20.1. Objetivo

Demonstrar que é possível criar e executar aplicações por meio de um designer visual, utilizando o Core independente do Flet.

O protótipo deverá validar a arquitetura antes do desenvolvimento da IDE completa.

## 20.2. Componentes mínimos

- Form.
- Column.
- Row.
- Label.
- Button.
- TextField.

## 20.3. Funcionalidades mínimas

- Criar formulário.
- Exibir a área de design.
- Arrastar componentes da paleta para dentro de containers de layout, com indicador de inserção.
- Reordenar componentes dentro de um container e movê-los entre containers.
- Selecionar componentes.
- Editar propriedades, inclusive as de layout.
- Exibir árvore de componentes.
- Salvar e abrir `.pydeiform`.
- Associar evento de clique a um método síncrono ou assíncrono.
- Criar o método de evento no `.py` preservando formatação e comentários.
- Executar aplicação.
- Preservar código Python separado do formulário.

## 20.4. Critérios de aceitação

O protótipo será considerado validado quando:

1. Um formulário puder ser criado sem editar manualmente seu JSON.
2. Componentes puderem ser adicionados, reordenados e movidos entre containers de layout visualmente.
3. Propriedades puderem ser alteradas pelo Object Inspector.
4. O arquivo `.pydeiform` puder ser salvo e reaberto sem perda de informações.
5. Um botão puder executar um método Python síncrono e outro botão um método assíncrono, sem congelar a interface.
6. O formulário puder ser executado pelo runtime Flet.
7. Alterações visuais não apagarem o código Python escrito manualmente.
8. A criação automática de um método de evento preservar, byte a byte, todo o restante do arquivo `.py`, incluindo formatação e comentários.
9. O formulário se reorganizar corretamente ao redimensionar a janela.
10. O Core puder ser testado sem inicializar o Flet.

---

# 21. Escopo da versão 1.0 e roadmap

## 21.1. Contexto

O PyDEI é um projeto pessoal, desenvolvido por uma única pessoa, sem prazo definido.

Por isso, o escopo da versão 1.0 deverá ser o menor possível que entregue a proposta do produto, e o desenvolvimento será feito em versões intermediárias usáveis.

## 21.2. Definição da versão 1.0

> Uma pessoa consegue criar uma aplicação desktop real usando apenas o PyDEI: desenhar as telas, escrever a lógica, executar, depurar e gerar um instalador. E depois consegue continuar o projeto sem o PyDEI.

Tudo o que não for necessário para esse ciclo fica para depois da versão 1.0.

## 21.3. Escopo da versão 1.0

| Área | Escopo |
|---|---|
| Plataforma | Windows (seção 21.5). |
| Idioma do Studio | Inglês (seção 21.6). |
| Projetos | Assistente de criação com um template ("Desktop App"). Abrir e salvar. Modo de confiança do projeto. |
| Designer | Layouts responsivos, indicador de inserção, reordenação, movimentação entre containers, árvore de componentes, Object Inspector, undo/redo, copy/paste, preview em diferentes tamanhos de janela. |
| Componentes | Form, Column, Row, Grid, Stack, TabView, Label, Button, TextField, TextArea, CheckBox, Select, Image, Table e Dialog. |
| Eventos | Métodos síncronos e assíncronos. Criação automática de métodos preservando formatação e comentários. |
| Editor de código | Destaque de sintaxe, autocomplete, diagnósticos, ir para definição, busca e substituição, múltiplas abas. |
| Execução | Executar, parar e reiniciar. Console com logs e erros. |
| Debugger | Breakpoints, step over, step into, step out, inspeção de variáveis, call stack e parada em exceções. |
| Build | Geração de instalador desktop para Windows, sem assinatura de código (seção 21.7). |
| CLI | `pydei new`, `pydei run` e `pydei build`. O Studio deverá usar a própria CLI internamente. |
| Independência | O projeto gerado roda com `python main.py` e o Runtime instalado via `pip`, sem o Studio. |

## 21.4. Fora do escopo da versão 1.0

| Item | Motivo |
|---|---|
| Linux e macOS | Serão suportados após a versão 1.0 para Windows (seção 21.5). |
| Sistema de plugins e SDK público | Uma API pública congela decisões cedo demais. Na 1.0, o registro de componentes existe, mas é interno. |
| Data Binding (seção 11) | Escopo grande. Na 1.0, a lógica lê e escreve os componentes diretamente. Previsto para a versão 1.1. |
| Container `Canvas` (posicionamento absoluto) | Caso de nicho; os layouts responsivos cobrem a maioria dos casos. |
| Demais componentes da seção 8.1 (DataGrid, TreeView, Switch, Slider, entre outros; DatePicker, campo de número, menu, barra de ferramentas, Radio, barra de progresso e gráfico entram na 0.4) | Serão adicionados gradualmente, conforme a necessidade. |
| Integração com git | O git pode ser usado fora do Studio. |
| Implantação, CI/CD e templates adicionais | Na 1.0, basta gerar o instalador. |
| Tradução do Studio | A 1.0 será apenas em inglês. |
| Assinatura de código | Ver seção 21.7. |
| Mobile e web | Etapa 2 (seção 14.1). |

## 21.5. Ordem das plataformas

O desenvolvimento seguirá esta ordem:

1. **Windows:** plataforma de desenvolvimento e da versão 1.0.
2. **Linux:** primeira plataforma após a 1.0.
3. **macOS:** última plataforma desktop.

Mesmo com essa ordem, o código não deverá usar recursos exclusivos do Windows fora de pontos isolados e identificados (por exemplo, caminhos, processos e instaladores), para que Linux e macOS possam ser adicionados sem reescrita.

Builds para macOS poderão ser feitos em máquinas macOS de serviços de CI, sem exigir um Mac físico.

## 21.6. Idioma

A interface do PyDEI Studio, as mensagens da CLI e a documentação da versão 1.0 serão em inglês.

Os textos da interface deverão ficar separados do código desde o início, para permitir traduções futuras sem alterações estruturais.

As traduções serão arquivos JSON em `pydei/studio/locales/<idioma>.json` (por exemplo, `pt-BR.json`), um por idioma, para que a comunidade possa contribuir com novas traduções sem mexer no código:

- **As chaves são as mesmas de `strings.py`, e não a frase em inglês.** Assim, corrigir um texto em inglês não quebra as traduções, e a mesma palavra pode ser traduzida de formas diferentes em contextos diferentes.
- **O inglês de `strings.py` é o padrão.** Uma chave ausente na tradução aparece em inglês.
- **Os campos de cada texto (`{name}`, `{code}`) são os mesmos do inglês.** Um teste verifica as chaves e os campos de cada arquivo de tradução.

## 21.7. Assinatura de código

Os instaladores do Studio e das aplicações geradas não serão assinados na versão 1.0.

A documentação de instalação deverá explicar os alertas de segurança exibidos pelo sistema operacional e como prosseguir com a instalação.

A assinatura poderá ser adotada no futuro, quando houver demanda de usuários.

## 21.8. Versões intermediárias

| Versão | Entrega |
|---|---|
| 0.1 | Protótipo (seção 20): fundação do repositório, Core, formato `.pydeiform`, designer básico e runtime. |
| 0.2 | Editor de código com language server, execução e console. A partir desta versão, o PyDEI já permite criar aplicações pequenas. |
| 0.3 | Debugger. |
| 0.4 | Designer completo e conjunto de componentes da versão 1.0. |
| 0.5 | Build do instalador para Windows e CLI. |
| 1.0 | Estabilização, documentação e lançamento. |

A partir da versão 0.2, o próprio PyDEI deverá ser usado para criar aplicações de teste, servindo como validação contínua do produto.

## 21.9. Critério de lançamento da versão 1.0

A versão 1.0 será lançada quando uma aplicação de exemplo real (por exemplo, um cadastro de contatos com SQLite) puder ser:

1. Criada inteiramente no PyDEI Studio, sem editar manualmente o `.pydeiform`.
2. Depurada pelo Studio.
3. Empacotada em um instalador para Windows.
4. Instalada e executada em uma máquina Windows sem Python e sem o PyDEI.
5. Executada e mantida fora do Studio, com `python main.py` e um editor convencional.

## 21.10. Após a versão 1.0

Sem ordem definida, exceto Linux antes de macOS:

- Suporte a Linux.
- Suporte a macOS.
- Data Binding (previsto para a versão 1.1).
- Sistema de plugins e SDK público.
- Container `Canvas`.
- Componentes adicionais.
- Integração com git.
- Implantação e CI/CD.
- Tradução do Studio, começando pelo português.
- Assinatura de código.

## 21.11. Etapa 2 — Mobile e web

Após a consolidação do desktop:

- Definir o modo de execução web: Python no servidor ou Python no navegador (WebAssembly).
- Definir as ferramentas de build mobile (SDK do Flutter, SDK do Android, JDK) e como o Studio as instala e gerencia. Builds iOS exigem macOS com Xcode.
- Validar as dependências do Runtime em Android, iOS e WebAssembly.
- Validar a execução das aplicações em Android, iOS e web.
- Implementar componentes compatíveis.
- Testar compatibilidade entre desktop, mobile e web.
- Distribuição web e publicação mobile.

## 21.12. Requisitos identificados da versão 1.0

Os requisitos da versão 1.0 recebem identificadores para rastreabilidade. Testes, tarefas e commits deverão referenciar esses identificadores. O detalhamento de cada requisito está na seção indicada.

**Requisitos funcionais**

| ID | Requisito | Seção |
|---|---|---|
| RF-001 | Criar projeto pela tela New Project: padrão (o template "Desktop App"), em branco ou customizado. | 5.1, 21.3 |
| RF-002 | Abrir e salvar projetos. | 5 |
| RF-003 | Modo de confiança do projeto. | 16.1 |
| RF-004 | Adicionar componentes arrastando da paleta para containers, com indicador de inserção. | 7.2 |
| RF-005 | Reordenar componentes e movê-los entre containers. | 7.2 |
| RF-006 | Árvore de componentes. | 7.5 |
| RF-007 | Object Inspector com abas de propriedades e eventos. | 7.6 |
| RF-008 | Undo/redo no designer. | 7.2 |
| RF-009 | Copy/paste no designer. | 7.2 |
| RF-010 | Preview do formulário em diferentes tamanhos de janela. | 7.2 |
| RF-011 | Componentes da versão 1.0. | 21.3 |
| RF-012 | Salvar e abrir `.pydeiform` com validação, versionamento e serialização determinística. | 6 |
| RF-013 | Associar eventos a métodos síncronos e assíncronos. | 10 |
| RF-014 | Criar métodos de evento preservando formatação e comentários. | 5.3, 10.2 |
| RF-015 | Editor de código com destaque de sintaxe, múltiplas abas, busca e substituição. | 12 |
| RF-016 | Autocomplete, diagnósticos e ir para definição via language server. | 12 |
| RF-017 | Executar, parar e reiniciar a aplicação, com console de logs e erros. | 13.1 |
| RF-018 | Debugger: breakpoints, step over/into/out, variáveis, call stack e parada em exceções. | 13.2 |
| RF-019 | Gerar instalador da aplicação para Windows. | 17 |
| RF-020 | CLI com `pydei new`, `pydei run` e `pydei build`. | 21.3 |
| RF-021 | Projeto executável sem o Studio, com `python main.py` e o Runtime instalado via `pip`. | 2.4, 21.3 |
| RF-022 | Verificação de novas versões do Studio, apenas com aviso e desativável. | 16.3 |
| RF-023 | Relatório de erros gerado localmente, sem envio automático. | 16.3 |
| RF-024 | Propriedade de rótulo acessível (`semantics_label`) no Object Inspector. | 19.7 |
| RF-025 | Gerar o `_ui.py` de cada formulário ao salvar e nos comandos `pydei run` e `pydei build`. | 5.3 |
| RF-026 | Configuração do projeto na seção `[tool.pydei]` do `pyproject.toml`. | 5.2 |
| RF-027 | JSON Schema publicado do formato `.pydeiform`. | 6.1 |

**Requisitos não funcionais**

| ID | Requisito | Seção |
|---|---|---|
| RNF-001 | Abertura do Studio em até 5 s. | 19.4 |
| RNF-002 | Abertura de projeto com 20 formulários em até 3 s. | 19.4 |
| RNF-003 | Resposta ao arrastar em até 50 ms com 200 componentes. | 19.4 |
| RNF-004 | Autocomplete em até 500 ms em 95% das solicitações. | 19.4 |
| RNF-005 | Diagnósticos em até 1 s após o fim da digitação. | 19.4 |
| RNF-006 | Aplicação executada em até 5 s. | 19.4 |
| RNF-007 | Studio ocioso com até 500 MB de memória. | 19.4 |
| RNF-008 | Instalador do Studio com até 250 MB. | 19.4 |
| RNF-009 | Instalador de aplicação mínima com até 100 MB. | 19.4 |
| RNF-010 | Nenhuma telemetria. | 16.3 |
| RNF-011 | Studio operável por teclado, com rótulos acessíveis, alto contraste e zoom. | 19.7 |
| RNF-012 | Interface em inglês, com textos separados do código. | 21.6 |
| RNF-013 | Instalação sem exigir Python, compilador ou `pip`. | 4.3 |
| RNF-014 | Ferramentas de análise de código em Python puro, sem Node.js. | 4.4 |
| RNF-015 | Core independente de interface, com 100% de cobertura de linhas e branches. | 4.5, 19.5 |
| RNF-016 | Tudo o que é distribuído com as aplicações sob MIT-0; licenças de terceiros geradas no build. | 2.1, 2.5 |
| RNF-017 | Python 3.14 embutido no Studio; projetos com Python 3.12 ou superior. | 4.1 |
| RNF-018 | Código específico do Windows isolado em pontos identificados. | 21.5 |
| RNF-019 | Uma aplicação gerada não é mais lenta que a mesma aplicação escrita direto em Flet: um evento envia só o que o código mudou. | 19.4 |

---

# 22. Critérios gerais de sucesso

O PyDEI será considerado bem-sucedido quando conseguir oferecer uma experiência de desenvolvimento visual produtiva, mantendo a liberdade e independência dos projetos criados.

Os principais resultados esperados são:

1. Desenvolver aplicações Python por meio de designer visual.
2. Criar formulários sem escrever manualmente toda a interface.
3. Associar eventos a métodos Python.
4. Reutilizar componentes.
5. Desenvolver aplicações desktop e, na etapa 2, mobile e web.
6. Compartilhar lógica e modelos entre plataformas sempre que possível.
7. Permitir extensão por terceiros.
8. Permitir manutenção dos projetos sem depender da IDE.
9. Preparar, empacotar e distribuir aplicações.
10. Automatizar tarefas de implantação.
11. Permitir comercialização dos produtos gerados, observadas as licenças das dependências.
12. Não exigir pagamento, royalties, publicidade ou atribuição ao PyDEI.

---

# 23. Decisões consolidadas e pontos em aberto

## 23.1. Decisões consolidadas

| Decisão | Definição |
|---|---|
| Nome | PyDEI |
| Significado | Python — Desenvolver, Empacotar e Implantar |
| Objetivo | IDE RAD open source |
| Linguagem das aplicações | Python |
| Licença do PyDEI | MIT (Studio, Designer, SDK e CLI) e MIT-0 (Core, Runtime, renderizadores, componentes e templates) |
| Licença das aplicações | Livre escolha do desenvolvedor |
| Royalties | Não |
| Taxas por aplicação | Não |
| Atribuição obrigatória | Não |
| Dependências | Prioridade para licenças permissivas, especialmente MIT |
| Tecnologia de interface (Studio e Runtime) | Flet |
| Distribuição do Studio | Instaladores nativos para Windows, macOS e Linux, sem exigir Python |
| Formato visual | JSON `.pydeiform` |
| Configuração do projeto | Seção `[tool.pydei]` do `pyproject.toml`; sem arquivo de projeto separado |
| Dependências dos projetos | `pyproject.toml` + `uv.lock`; sem `requirements.txt` |
| Arquivos de cada formulário | `.pydeiform` + `.py` do usuário + `_ui.py` gerado, lado a lado, ligados por convenção de nome |
| Esquema do formato | JSON Schema publicado do `.pydeiform` |
| Separação visual/lógica | `.pydeiform` (visual) + `.py` (lógica do usuário) + `_ui.py` (gerado) |
| Arquitetura | Core independente de interface |
| Produtos principais | Studio, Runtime e SDK |
| Ferramenta de automação | CLI |
| Destinos pretendidos | Desktop (etapa 1, atual); mobile e web (etapa 2, após a consolidação do desktop) |
| Equipe | Projeto pessoal, uma pessoa, sem prazo |
| Versão 1.0 | Ciclo completo desenhar, codificar, executar, depurar e empacotar, para Windows (seção 21) |
| Ordem das plataformas desktop | Windows, depois Linux, depois macOS |
| Idioma do Studio | Inglês, com textos separados do código (`strings.py`, por chave); traduções futuras em `pydei/studio/locales/<idioma>.json`, com as mesmas chaves e o inglês como padrão (seção 21.6) |
| Assinatura de código | Não na versão 1.0 |
| Versões de Python | Studio com 3.14 embutido; projetos com 3.12 ou superior, acompanhando o Flet |
| Telemetria | Nenhuma |
| Atualizações do Studio | Apenas aviso de nova versão, desativável |
| Requisitos da versão 1.0 | Identificados como RF-xxx e RNF-xxx (seção 21.12) |
| Modelo de layout | Layouts responsivos como padrão; posicionamento absoluto apenas no container `Canvas`, e distância até as bordas no `Stack`. Rolagem é a propriedade `scroll` de Column, Row e Tab, sem um componente ScrollView (spec `2026-12-26-layout-components-design.md`) |
| Inteligência de código | python-lsp-server com Jedi e pyflakes (Python puro); Pyright descartado |
| Edição automática de código | Preserva formatação e comentários; implementada com parso |
| Ambiente do projeto | `.venv` próprio, sincronizado com `uv sync` pelo Studio ao abrir o projeto e antes do Run; `[tool.pydei] python` escolhe a versão; até a 0.5, o `pydei-runtime` vem do workspace como dependência editável (spec `2026-12-08-project-env-design.md`) |
| Execução e console | O Run executa o arquivo escolhido na barra de ferramentas (por padrão, `src/main.py`) com o interpretador do projeto e mostra stdout e stderr (destacado) na aba Console de um painel inferior recolhível com abas, limitado a 5 000 linhas; o app recebe `PYTHONUNBUFFERED=1` e `PYDEI_STUDIO=1`, e só com essa variável a janela vem para a frente (spec `2026-12-08-run-console-design.md`) |
| Configurações de execução | Com nome, em `[[tool.pydei.run]]` do `pyproject.toml`: arquivo, argumentos, pasta e variáveis; o valor das variáveis locais fica só nas preferências do Studio (spec `2026-12-25-run-configurations-design.md`) |
| Editor de código | Monaco (MIT) num WebView2, dentro de uma extensão Flet própria do PyDEI; o Studio roda num cliente Flet compilado com `flet build`; cliente LSP em Python conversando com o Monaco por mensagens; plano B: `code_forge` (spec `2026-12-08-editor-validation-design.md`). O controle fica no pacote `pydei-editor` (MIT); `scripts/build_client.py` baixa o Monaco com versão e hash fixados em `monaco.json` e compila o cliente em `build/studio-client/` (spec `2026-12-08-studio-client-design.md`). Abas (0.2): um Monaco só, com um *model* por arquivo aberto; aba de prévia como no VS Code (clique simples troca a prévia, editar ou clicar duas vezes fixa); BOM e quebra de linha (LF/CRLF) do arquivo preservados; fechar aba ou o Studio com alterações pergunta Save / Don't Save / Cancel; mudança fora do Studio recarrega a aba sem alterações e pergunta na aba alterada (spec `2026-12-13-tabbed-editor-design.md`). Busca (0.2): no arquivo, o Find/Replace do próprio Monaco, também pelo menu Edit; no projeto, um painel na barra lateral com busca em Python puro (`pydei.designer.search`), por linha, nos arquivos que o Explorer mostra, até 500 resultados; substituir em vários arquivos (0.4) mostra a prévia, muda a aba do arquivo aberto e grava direto no arquivo fechado (specs `2026-12-13-search-replace-design.md` e `2026-12-26-find-replace-design.md`) Integração com o designer (0.2): criar um evento abre o método no editor; com o arquivo aberto, o método entra no texto da aba sem salvar. |
| Janelas do Studio | Duas janelas abertas ao mesmo tempo, no mesmo processo Python: a principal (menu, barra de atividades, Explorer, editor e console) e a do designer (paleta, área de design, árvore e Inspector). O Flet não abre uma segunda janela pelo Python, então cada janela é um `ft.run_async` no mesmo loop, compartilhando o estado (spec `2026-12-09-project-explorer-design.md`) |
| Aparência do Studio | Tema próprio "azul e dourado do Python", escuro e claro, com a escolha (Dark, Light, System) salva entre sessões; ícones e logo próprios; a área de design mantém a aparência do runtime (tarefa 8.1) |
| Language server | `pylsp` no ambiente do Studio, com o Jedi apontado para o `.venv` do projeto; sincronização incremental das abas Python; reinício automático, limitado a três quedas em 60 s (tarefa 9) |
| Diagnósticos | Pyflakes via `pylsp`; marcas no Monaco, total de problemas na aba e aba Problems com os arquivos abertos (não o projeto inteiro); diagnósticos também nos `_ui.py`; p95 ≤ 1 s medido por teste automatizado (tarefa 10) |
| Autocomplete | Jedi via `pylsp`; a lista abre sozinha ao digitar (padrão do Monaco) e com Ctrl+Espaço; o item selecionado mostra tipo e documentação (`completionItem/resolve`); métodos entram com parâmetros como snippet; aquecimento do Jedi ao subir o servidor; p95 ≤ 500 ms medido por teste automatizado (tarefa 11) |
| Ir para definição | Jedi via `pylsp`; F12, Ctrl+clique e Peek nativos do Monaco, com o texto dos arquivos fechados enviado ao editor; o destino abre em aba de prévia; arquivos fora do projeto e do `.venv` abrem somente leitura e não vão para o language server; Alt+← volta à posição de origem (tarefa 12) |
| Eventos | Métodos síncronos e assíncronos |
| Cores e espaçamentos | Cor fixa (`#RRGGBB`) ou papel do tema, que acompanha o claro e o escuro; margem e *padding* com um número ou com os lados pelo nome (spec `2026-12-25-property-types-design.md`) |
| Diálogos | Cada Dialog é um formulário próprio, com os três arquivos, aberto pelo código, que recebe o resultado, em `def` e `async def`. No `.pydeiform`, a raiz é do tipo `Dialog`. O código preenche os campos da instância e lê o retorno de `show()` ou `show_async()`. Os botões têm `default` (Enter), `cancel` (Esc) e `result`. Mensagens prontas: `show_message` e `confirm` (spec `2026-12-26-table-dialog-design.md`) |
| Table | Colunas no designer e linhas pelo código, com cabeçalho fixo; não usa o `DataTable` do Flet (spec `2026-12-26-table-dialog-design.md`) |
| Tema do canvas | Só uma visualização no designer (System, Light ou Dark), guardada nas preferências do Studio; o app segue o Windows (spec `2026-12-26-canvas-look-design.md`) |
| Preview | No lugar da área de design, com o formulário do runtime e sem o código do usuário (spec `2026-12-26-preview-design.md`) |
| Área de design | Igual ao app, com o indicador de inserção e as marcações de seleção sobrepostos, sem mudar o layout; zoom e pan pelo `InteractiveViewer` do Flet (spec `2026-12-25-components-validation-design.md`) |
| Debugger | debugpy, dependência só do Studio: o app é executado pela pasta do debugpy do Studio com o Python do projeto, e nada é instalado no projeto. O Studio conversa com ele por um cliente DAP próprio. Numa pausa, o app inteiro para, em eventos `def` e `async def`. A parada em exceções usa o filtro `userUnhandled`, sem mudar o runtime. O RNF-014 (Python puro) não se aplica. O `pydevd` (EPL-1.0) é exceção de licença, §2.6 (spec `2026-12-25-debugpy-validation-design.md`) |
| Desempenho das aplicações geradas | O runtime desliga a comparação automática da página que o Flet faz depois de cada evento e atualiza só os controles que mudaram. O Core não usa mais o Pydantic: o modelo são `dataclasses`, porque importar o Pydantic custava mais que ler o formulário, em toda aplicação (RNF-019, spec `2026-12-26-runtime-performance-design.md`) |
| Desempenho do designer e testes de interface | A área de design e a árvore atualizam só o que mudou (RNF-003). Os testes de interface são próprios, com as janelas reais e o mouse real, num job do CI; o `flet test` foi avaliado e recusado: leva 5 minutos, exige o Flutter SDK e testa um app empacotado de uma janela, e o Studio tem duas (spec `2026-12-26-designer-performance-design.md`) |
| Renomear no código do usuário | Renomear um componente ou método pelo designer mostra as linhas do `.py` que mudam e, com confirmação, troca só os nomes na classe do formulário (`def` e `self.<nome>`). O resto do arquivo fica igual, byte a byte. Um método sem evento fica no código. |
| Renomear formulários | Pelo Explorer ou pelo Inspector, com as linhas mostradas antes. Mudam os três arquivos, as classes, o `pyproject.toml` e os imports nos outros arquivos, tudo ou nada. Não entra no undo. |
| Fechar a janela | O `on_close` do Form mantém a janela aberta quando devolve `False`. Um erro a mantém aberta uma vez; na tentativa seguinte com erro, ela fecha. Pelo código, `self.close()` faz o mesmo que o X. O nome `close` continua livre para um componente de um Form, que nesse caso esconde o método. |
| Segurança ao abrir projetos | Modo de confiança do projeto |
| Documentação do projeto | Site MkDocs + Material (`mkdocs.yml` na raiz, fontes em `docs/`); documentos de desenvolvimento em português em `docs/desenvolvimento/`; site em inglês, com o guia do usuário em `docs/guide/` a partir da versão 0.2, publicado no GitHub Pages a cada release (`main`) |
| Nomes de componentes | Identificador Python único, sem palavras reservadas, sem prefixos `_` e `on_`, e sem os nomes usados pela classe `Form` (`components`, `controls`, `handler`, `load_event`, `page`). Num Dialog, também não valem `show`, `show_async` e `close` |
| Tela inicial e criação de projetos (0.4) | Sem pasta na linha de comando, o Studio mostra New Project, Existing Project e as novidades da versão; o designer só abre com um projeto. New Project oferece projeto padrão (tarefa 17), em branco (só o mínimo para rodar) e customizado (tarefa 18), e a caixa Use Git, que roda `git init` e cria o `.gitignore`. Com um projeto aberto, outro projeto abre em outro Studio. |
| Projeto padrão (0.4) | Entrega bibliotecas e arquitetura, sem telas nem tabelas prontas: SQLAlchemy, Alembic, cryptography, keyring, httpx, platformdirs, openpyxl, reportlab, Pillow e pytest (só no desenvolvimento), todas com licença permissiva. O `httpx` foi preferido ao `requests` porque o Flet já o traz. O banco e as migrations vêm ligados, com um arquivo por modelo em `src/db/models/` (spec `2026-12-27-standard-project-design.md`) |
| Projeto customizado (0.4) | A pessoa marca as bibliotecas numa lista rolável, que começa vazia. SQLAlchemy e Alembic são um item só, e Database traz App folders junto. As pastas são as do projeto padrão, mas o código pronto, os testes e o README só trazem o que foi marcado. Os dois projetos usam a mesma lista, `LIBRARIES` (spec `2026-12-27-custom-project-design.md`) |
| Configuração do projeto (0.4) | Menu Project > Project Settings…, com os dados do aplicativo e as bibliotecas. O nome que as pessoas veem fica em `product` de `[tool.flet]`; o `name` de `[project]` não muda, porque a pasta dos dados do aplicativo depende dele. O título é de cada formulário, mas o do principal nasce com o nome do aplicativo e o acompanha até ser trocado. O ícone é `src/assets/icon.ico`. A tela instala e remove bibliotecas, mas não cria código (spec `2026-12-27-project-settings-design.md`). |
| DatePicker (0.4) | A pessoa digita a data ou a escolhe no calendário. No código, `value`, `min_date` e `max_date` são `datetime.date`; no `.pydeiform`, textos `AAAA-MM-DD`. O formato e o idioma são os do Windows, e não uma propriedade. Um texto inválido deixa `value` em `None` e `valid` em `False` (spec `2026-12-27-date-picker-design.md`). |
| NumberField (0.4) | `value` é `Decimal`; no `.pydeiform`, um texto como `1234.50`. Os separadores são os do Windows e a moeda vem de `prefix`. Um texto que poderia ser dois números é erro, não palpite. O que o código atribui é arredondado, com o meio para cima (spec `2026-12-27-number-field-design.md`). |
| Biblioteca de gráficos (0.4) | `flet-charts`, na versão do Flet. Entra só pelo Project Settings, e não nos projetos novos (`TAREFAS04.md`, tarefa 28). |
| Máscara no TextField (0.4) | Propriedade `mask`, com `0`, `L`, `A` e `\|` para alternativas. `value` vem sem a pontuação e `text` com ela. Um texto que não cabe aparece em vermelho, sem erro no código (spec `2026-12-27-text-mask-design.md`). |
| Valor e busca do Select (0.4) | `options` é uma lista de textos ou, só no código, um dicionário com o texto de cada valor. `search`, definida no designer, troca o menu por uma janela de busca (spec `2026-12-27-select-value-design.md`). |
| Table como lista (0.4) | O número de uma linha é sempre o de `rows`, em qualquer ordem ou página. Ordenar pelo cabeçalho, formato por coluna, `row_color`, `multi_select` com caixas e `page_size` (spec `2026-12-27-table-list-design.md`). |
| Telas na mesma janela (0.4) | `FormView` é a área em que outro `Form` aparece, posto pelo código ou escolhido no designer. Guardar o objeto mantém a tela viva. Evento `on_show`; ao fechar, as telas guardadas também são perguntadas (spec `2026-12-27-screens-design.md`). |
| Menus e atalhos (0.4) | `MenuBar`, `Menu`, `MenuItem`, `Separator`, `ContextMenu` e `ToolBar` são componentes, e cada um aponta para o método; não há uma ação única. `Button` e `MenuItem` têm `shortcut`, e onze componentes têm `context_menu`. O menu de contexto aceita submenus (spec `2026-12-27-menus-design.md`). |
| Arquivos e pastas (0.4) | `open_file`, `open_files`, `save_file` e `choose_folder`, em versões comum e `async`, devolvem `Path`. Salvar usa a janela do Windows direto, porque a do Flet esvazia o arquivo antes de o aplicativo gravar (spec `2026-12-27-file-dialogs-design.md`). |
| Componentes de apoio (0.4) | O `RadioGroup` é um componente só, com uma lista de opções igual à do `Select`. A `StatusBar` é um container preso embaixo do formulário, um por formulário. A `ProgressBar` fora dos limites fica vazia ou cheia, sem erro. O `Chart` (barras, linhas e pizza) usa o `flet-charts`, que só entra no projeto pelo Project Settings; o componente fica sempre na paleta, e o Studio avisa quando falta a biblioteca (spec `2026-12-27-support-components-design.md`). |
| Menu Database (0.4) | Cria models e migrações sem terminal, com o Alembic do projeto rodando no Python dele. Só aparece com as pastas do projeto padrão. Run Tests roda o pytest no lugar do app. |
| Teclado no Explorer (0.4) | Um clique abre o arquivo e deixa o teclado no Explorer, onde F2 renomeia. O segundo clique vai para o texto. Abas com o mesmo nome de arquivo mostram a pasta. |
| Cores no Console (0.4) | O Console desenha as cores que o pytest e o app mandam, com as cores do tema. No stderr, avisos ficam amarelos e logs `INFO` e `DEBUG` na cor normal. Run Tests usa `--tb=short`. |
| Opções com vírgulas (0.4) | Uma única linha com vírgulas vira várias opções, porque uma opção só não é escolha. Com mais de uma linha, a vírgula faz parte do texto. Nas séries de um Chart, a vírgula sempre faz parte do nome. |
| Eventos na Component Tree (0.4) | Um raio marca quem tem evento, e um aviso vermelho, o evento cujo método não existe no código. Ao renomear, se o método antigo não existe e o novo já existe, o evento passa a usar o novo. |
| Modo de confiança (0.4) | A resposta fica por pasta nas preferências do Studio, inclusive a de abrir restrito. No modo restrito não há Run, Debug, `uv` nem language server; o designer e o preview funcionam, porque não importam código do projeto. File > Stop Trusting This Project revoga na hora. |

## 23.2. Pontos que precisam de validação

- Disponibilidade do nome PyDEI como marca e domínio.
- Disponibilidade dos nomes de pacotes e identificadores nos repositórios e índices públicos.
- Maturidade do Flet: a versão 1.0 foi lançada em setembro de 2026 e o projeto é mantido principalmente por uma empresa. Acompanhar a estabilidade da API e manter o Core independente para permitir troca de renderizador.
- Personalização visual do Studio para uma experiência próxima à de IDEs como o Visual Studio.
- Editor de código: acessibilidade do Monaco num WebView2 desenhado em textura, e WebView para Flutter no Linux e no macOS (decisão em §23.1).
- Estratégia de empacotamento desktop. O `flet build windows` exige, na máquina que gera o app, o Visual Studio com o workload "Desktop development with C++", o Modo de Desenvolvedor do Windows e o Flutter SDK (instalado automaticamente). Isso conflita com a instalação amigável (RNF-013) quando o usuário gera instaladores pelo Studio. O `flet build` também não gera instalador nem assina o app: o instalador precisa de uma ferramenta à parte (por exemplo, Inno Setup). Alternativa avaliada: `flet pack` (PyInstaller), que não exige Visual Studio nem Flutter, mas só suporta as extensões já incluídas no cliente do Flet. Decidir antes da versão 0.5.
- Apps PyDEI com mais de um formulário em janelas separadas (por exemplo, a ficha de um funcionário e as verbas de pagamento abertas lado a lado). O Flet 1.1.4 não abre uma segunda janela a partir do Python. O Studio usa vários `ft.run_async` no mesmo processo (tarefa 5 da 0.2), e o mesmo caminho serve para os apps, com custos: um processo Flutter por janela, sem janela dona e sem modal entre janelas. Alternativas dentro de uma janela: abas, painéis lado a lado e janelas internas (MDI). Decidir quando o runtime ganhar navegação entre formulários, com o que o Studio ensinar. Os diálogos já estão decididos (§23.1).
- Estratégias de implantação.
- Etapa 2: modo de execução web, ferramentas de build mobile e compatibilidade das dependências do Runtime com Android, iOS e WebAssembly.
- Modelo definitivo de plugins e isolamento.
- Conjunto inicial completo de componentes.
- Suporte e estratégia para diferentes sistemas operacionais.
- Compatibilidade de recursos entre renderizadores.

---

# 24. Diretriz final do projeto

O PyDEI deverá ser desenvolvido como uma ferramenta de criação de software, e não como uma plataforma que controla ou limita os produtos criados por seus usuários.

Sua função será oferecer produtividade, liberdade tecnológica e recursos integrados para desenvolvimento visual, execução, preparação, empacotamento e implantação de aplicações.

O PyDEI deverá permitir que desenvolvedores concentrem seus esforços na criação de soluções, sem abrir mão do controle sobre o código, a arquitetura, a distribuição e o licenciamento de seus produtos.

**Qualquer pessoa deverá poder utilizar o PyDEI gratuitamente para criar e comercializar aplicações open source ou proprietárias, sem pagar royalties, sem obrigação de atribuição e sem precisar manter vínculo com a ferramenta.**

O sucesso do PyDEI deverá ser medido pela qualidade das aplicações que seus usuários conseguem desenvolver e pela liberdade que a ferramenta proporciona, não pela dependência que essas aplicações mantêm da própria IDE.