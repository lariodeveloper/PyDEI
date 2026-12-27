# DatePicker

Tarefa 20 do `TAREFAS04.md`. Aprovada em 2026-12-27.

## O componente

Um campo onde a pessoa digita a data, com um botão que abre o calendário do Flet.

- **No código**, `value`, `min_date` e `max_date` são `datetime.date` ou `None`. Um `datetime` perde a hora; um texto dá `TypeError`.
- **No `.pydeiform`**, são textos ISO (`"2026-12-31"`), que não dependem do país. É o tipo de propriedade novo `Date`.
- **Propriedades:** as três datas e as do TextField que fazem sentido: `label`, `hint`, `read_only`, `disabled`, `autofocus`, texto e caixa. Eventos: `on_change`, `on_focus` e `on_blur`.
- **Só data.** Hora fica como pendência.

## Decisões

1. **Formato e idioma do Windows de quem usa o app**, lidos de `Control Panel\International` (`sShortDate` e `LocaleName`). Do formato valem só a ordem e o separador: a data aparece sempre com dois dígitos no dia e no mês e quatro no ano. Fora do Windows, o formato é o ISO, até a versão para Linux.
2. **Digitação flexível:** com ou sem separador, e com o ano de dois dígitos (até 49 é 20xx, como no Windows). Uma data ISO colada também vale. O texto se ajusta no Enter ou ao sair do campo.
3. **Texto inválido ou fora dos limites:** o campo fica vermelho e mostra o formato, ou `≥`/`≤` com o limite. `value` é `None` e `valid`, que só existe no código, é `False`.
4. **`value` é lido do texto na hora**, e não do último evento: um botão clicado logo depois de digitar já vê a data nova.
5. **`on_change` acontece quando a data muda**, no Enter, ao sair do campo ou ao escolher no calendário, e não a cada tecla. Atribuir pelo código não o dispara, como nos outros campos.
6. **Atribuir uma data fora dos limites dá `ValueError`**, como um Select com um valor que não está nas opções. Ler `None` depois apagaria a data de um registro antigo sem aviso.
7. **Enter clica o botão `default`**, como num TextField, mas não com uma data inválida.
8. **O dia do calendário** vem do Flet como meia-noite em UTC; o runtime converte para a hora local antes de tirar a data. Sem isso, a leste de Londres viria o dia anterior.
9. **Esc com o calendário aberto** fecha só o calendário, e não clica o botão `cancel`.

## No designer

- O Inspector mostra a data em ISO, com um botão que abre o calendário no idioma do Windows.
- Mudar um limite e deixar o `value` de fora tira o `value`, como as opções de um Select.

## Alternativas descartadas

- **Só o calendário, sem digitar:** lento para uma data de nascimento e ruim no teclado.
- **Propriedade de formato:** o mesmo app mostraria a data errada em outro país.
- **`value` como texto:** cada app teria de converter e validar.
