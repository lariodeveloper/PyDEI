# Designer

The **PyDEI Designer** window is where you draw a form. To open a form, click its `.pydeiform` file in the Explorer. If the window is closed, choose **View > Designer**.

![The Designer: components and tree on the left, the form in the middle, the Object Inspector on the right](images/designer.png)

## Add and move components

- **Add:** drag a component from **Components** to the form, or double-click it to add it next to the selected component. To find one quickly, type in the search field; ++esc++ clears it.
- **Move:** drag a component that is already on the form to another place, even into another container. You can also drag it in the **Component Tree**: a line shows if it goes before or after the one under the mouse, and an outline shows that it goes into that container.
- **Where it goes:** while you drag, a blue line shows the place. Over a component, the half under the mouse decides between before and after it. To put something beside a container, point at its border. A blue frame means *into this container*.
- **Select:** click it on the form or in the **Component Tree**.
- **Delete:** select it and press ++delete++.
- **Copy and paste:** ++ctrl+c++ copies, ++ctrl+x++ cuts, ++ctrl+v++ pastes and ++ctrl+d++ duplicates, with everything inside a container. The right-click menu has the same commands.
- **Save:** press ++ctrl+s++. A `*` in the window title means there are changes to save.
- **Undo:** press ++ctrl+z++ to undo the last change, and ++ctrl+y++ or ++ctrl+shift+z++ to redo it. The buttons above the form do the same.

!!! note
    Undoing a new event only unbinds it. Its method stays in your code, and the Designer tells you so.

### Rename a component

Select it, press ++f2++ and type the new name. When your code uses the component, the Designer shows each line before and after the change and asks what to do:

- **Rename** changes the name in your code too: `self.save` becomes `self.confirm`, and `on_save_click` becomes `on_confirm_click`.
- **Only in the form** leaves your code as it is. Lines that use the old name stop working until you change them.

Undoing the change asks the same question the other way around.

!!! warning
    Only the form's own class changes. If another file uses the component, such as `dialog.name` in the form that opened a dialog, change that file yourself.

### Rename a form

Select the form and change its **name** in the Object Inspector, or right-click one of its files in the Explorer and choose **Rename**. Use lowercase letters, digits and `_`, such as `customer_form`.

The forms that show it in a [FormView](#formview) change too. The Studio shows every line that changes and, when you click **Rename**, changes all of it: the form's three files, its class, `pyproject.toml`, and the files of the project that import the form. If one of them cannot be written, everything goes back to what it was.

- Files with unsaved changes are saved first. The question says which ones.
- ++ctrl+z++ does not undo it, and you can no longer undo older changes of the form. To go back, rename it again.
- The `title` of the window, comments and texts stay the same.

### Change the size

Select one component and drag one of its small squares: the right one changes the width, the bottom one the height, and the corner both. The new size shows while you drag. Let go outside the **Design Area** to give up.

A square is missing when the container decides that size, for example with `expand` on. In a form or a dialog, the squares change the size of the window.

### Look closer

The form is drawn in its window, at its real size. A form that does not fit opens smaller.

| To | Do this |
|---|---|
| Zoom | Hold ++ctrl++ and turn the wheel, press ++ctrl+plus++ or ++ctrl+minus++, or use the buttons above the form |
| Go back to 100% | Press ++ctrl+0++ |
| See the whole form | Click **Fit in the window** |
| Move the view | Drag the background or an empty part of the form, or turn the wheel; with ++shift++ it goes sideways |

The last button above the form shows it in the light or the dark theme. This changes only the Designer: your app follows the theme of Windows.

### Try the form

Press ++ctrl+p++, or click **Preview** above the form, to use the form without running the app. You can type, check boxes, change tabs and go from field to field with ++tab++. Press ++ctrl+p++ again to go back.

To see it in another size, choose one from the list, type the width and the height, or drag the squares of the window. Nothing you do in the preview changes the form, and what you typed is gone when you go back.

Your code does not run: the buttons do nothing, and a **Table** shows three sample rows. A **FormView** shows the form chosen in the Object Inspector. To try the code, run the app.

### Where a copy goes

A copy is pasted at the end of the selected container, or after the selected component. With nothing selected, it goes to the end of the form. You can also open another form of the project and paste there.

A name already used in the form gets another number, such as `button3`. In the same form, the copy calls the same event methods. In another form its events are empty, because the methods are not in that form's code.

### Several components at once

Hold ++ctrl++ and click to add a component to the selection or take it out. In the **Component Tree**, hold ++shift++ and click to select everything in between. Then you can:

- Delete, copy or drag them together.
- Right-click and choose **Wrap in Row** or **Wrap in Column** to put them in a new container. They must be in the same container.
- Change a property of all of them in the Object Inspector. It shows the properties they have in common, and *mixed* where the values differ.

## Use the keyboard

Everything in the Designer works without the mouse. The **Component Tree** takes the keys: it has a blue outline when it is ready for them. Clicking a component also gets it ready.

| Key | What it does |
|---|---|
| ++f6++, ++shift+f6++ | Go to the next or the previous panel: Components, Component Tree, Object Inspector |
| ++up++, ++down++, ++home++, ++end++ | Select another component |
| ++shift+up++, ++shift+down++ | Select several |
| ++right++, ++left++ | Open or close a container, or go into it or out of it |
| ++alt+up++, ++alt+down++ | Move the component inside its container |
| ++alt+left++ | Move it out, after the container |
| ++alt+right++ | Move it into the container next to it |
| ++enter++ | Open its default event method |
| ++f2++ | Rename it |
| ++shift+f10++ | Open the right-click menu |

The arrows follow the order of the tree, also in a Row.

To add a component, select the container, press ++shift+f6++, type part of the name, such as `but`, and press ++enter++. Press it again to add another one. You can also press ++tab++ to reach a card and ++enter++ to add it.

## Layout

You place components inside containers, and the containers arrange them, so the form adapts to the size of the window. The form in the designer has the same sizes as in the app. Only an empty container is different: it shows *drop here*.

- A **Column** puts its components one below the other.
- A **Row** puts them side by side.
- A **Grid** lines them up in columns of the same width and continues on the next line.
- A **Stack** puts them one over the other, each where you drop it.
- A **TabView** shows one page at a time, and you choose it by its tab.
- Containers go inside other containers. A Row inside a Column is the usual way to line up buttons under a field.

Turn on `expand` to make a component fill the free space of its container. It needs a container with a limited size: inside a Column with `scroll`, or a Row with `wrap` or `scroll`, leave it off. A Column inside another Column also needs its own `expand` on before its components can use it.

## Object Inspector

The **Properties** tab groups the properties of the selected component. A property in **bold** has been changed, and the button next to it restores the default. The **Events** tab is described in [Events](events.md).

Property names are the same ones you use in the code. To find one, type part of its name in **Search properties**, such as `max`; ++esc++ clears it. The search stays while you select other components.

In the Inspector, a property that reads *auto* has no value: the component decides. Clear the field to go back to *auto*.

### Colors

Click the square next to a color to choose it from a list, or type it.

A color is `#RRGGBB`, such as `#253142`, or a theme color. A theme color changes with the light and the dark theme of Windows, so the text stays readable in both. Pair each background with its `on_` color, such as `primary` and `on_primary`.

Theme colors: `primary`, `on_primary`, `primary_container`, `on_primary_container`, `secondary`, `on_secondary`, `secondary_container`, `on_secondary_container`, `tertiary`, `on_tertiary`, `tertiary_container`, `on_tertiary_container`, `error`, `on_error`, `error_container`, `on_error_container`, `surface`, `on_surface`, `on_surface_variant`, `surface_container_low`, `surface_container`, `surface_container_high`, `outline`, `outline_variant`.

### Spacing

`margin` and `padding` are one number for the four sides, or only the sides you want. In the Inspector, type `8` or `left 8, top 4`, or click the button next to the field to set each side. In the code:

```python
self.title_label.margin = 8
self.title_label.margin = {"left": 8, "top": 4}
```

### Fonts

The button next to `font_family` lists the fonts installed in your Windows. A computer without the font shows the app with the default one, so prefer fonts that come with Windows, such as Segoe UI, Arial or Consolas.

## Components

These are the components of this version. Every one except the Form also has a `name`, which you choose.

### Common properties

Every component has the ones marked *all*, except the Form, the Dialog, the Tab and the parts of a menu.

| Property | Default | Components | What it does |
|---|---|---|---|
| `tooltip` | empty | all | Text shown when the mouse stops over the component |
| `expand` | off | all | Fill the free space of the container |
| `width` | auto | all | Fixed width |
| `height` | auto | all | Fixed height |
| `min_width` | auto | all | Never narrower than this |
| `min_height` | auto | all | Never shorter than this |
| `max_width` | auto | all | Never wider than this |
| `max_height` | auto | all | Never taller than this |
| `margin` | `0` | all | Space outside the component |
| `padding` | `0`, auto in `Button`, `TextField`, `TextArea`, `Select`, `DatePicker` and `NumberField` | all | Space between the edge of the component and its content |
| `bgcolor` | auto | all | Background color |
| `border_radius` | `0`, auto in `Button`, `TextField`, `TextArea`, `Select`, `DatePicker` and `NumberField` | all | How round the corners are |
| `visible` | on | all | Off hides the component, and the others take its place. The designer shows it faded |
| `context_menu` | empty | `Column`, `Row`, `Grid`, `Stack`, `FormView`, `TabView`, `Label`, `Button`, `Image`, `Table`, `Chart`, `ToolBar`, `StatusBar` | The [ContextMenu](#contextmenu) that the right button opens |
| `disabled` | off | `Column`, `Row`, `Grid`, `Stack`, `FormView`, `TabView`, `Button`, `TextField`, `TextArea`, `CheckBox`, `Select`, `RadioGroup`, `DatePicker`, `NumberField`, `Table`, `ToolBar`, `StatusBar` | It cannot be used. In a container, neither can what is inside |
| `color` | auto | `Label`, `Button`, `TextField`, `TextArea`, `CheckBox`, `Select`, `RadioGroup`, `DatePicker`, `NumberField` | Color of the text |
| `font_family` | empty | `Label`, `Button`, `TextField`, `TextArea`, `CheckBox`, `Select`, `RadioGroup`, `DatePicker`, `NumberField` | Name of a font installed in Windows, such as `Consolas` |
| `bold` | off | `Label`, `Button`, `TextField`, `TextArea`, `CheckBox`, `Select`, `RadioGroup`, `DatePicker`, `NumberField` | Bold text |
| `italic` | off | `Label`, `Button`, `TextField`, `TextArea`, `CheckBox`, `Select`, `RadioGroup`, `DatePicker`, `NumberField` | Italic text |
| `semantics_label` | empty | `Label`, `Button`, `TextField`, `TextArea`, `CheckBox`, `Select`, `RadioGroup`, `DatePicker`, `NumberField`, `Image` | What a screen reader says instead of the text, such as `Close` for a button that shows `X`. For an Image, what it shows |

!!! note
    In a Column with `horizontal_alignment` set to `stretch`, `width` and `max_width` have no effect.

### Form

The window itself. Its name is the name of the file.

| Property | Default | What it does |
|---|---|---|
| `title` | file name | Text in the title bar. The first form of a project has the name of the app |
| `width` | `800` | Width of the window when it opens |
| `height` | `600` | Height of the window when it opens |
| `min_width` | auto | The user cannot make the window narrower than this |
| `min_height` | auto | The user cannot make the window shorter than this |
| `bgcolor` | auto | Background color |
| `resizable` | on | The user can change the size of the window |
| `maximized` | off | The window opens maximized |

Events: `on_load`, `on_show` (after it, and each time a [form inside another](#forms-in-the-same-window) appears again) and `on_close` (the user closes the window; your method can [keep it open](events.md#ask-before-the-window-closes)).

### Dialog

A form that opens over the window. See [Dialogs](#dialogs).

| Property | Default | What it does |
|---|---|---|
| `title` | file name | Text at the top |
| `width` | `400` | Width of the box, 280 or more |
| `height` | auto | Height of the box. Without one, it has the height of what is inside, and `expand` does nothing for the components directly in it |
| `bgcolor` | auto | Background color |
| `border_radius` | `28` | Rounded corners: 0 makes them square |

Event: `on_load`, each time it opens.

### Column

| Property | Default | What it does |
|---|---|---|
| `spacing` | `10` | Space between the components |
| `alignment` | `start` | Vertical position: `start`, `center`, `end`, `space_between`, `space_around` or `space_evenly` |
| `horizontal_alignment` | `start` | Horizontal position: `start`, `center`, `end` or `stretch` |
| `scroll` | off | Show a scroll bar when the content does not fit |

### Row

| Property | Default | What it does |
|---|---|---|
| `spacing` | `10` | Space between the components |
| `alignment` | `start` | Horizontal position: `start`, `center`, `end`, `space_between`, `space_around` or `space_evenly` |
| `vertical_alignment` | `center` | Vertical position: `start`, `center`, `end` or `stretch` |
| `wrap` | off | Continue on the next line when the content does not fit |
| `scroll` | off | Show a scroll bar when the content does not fit. With `wrap` on, it has no effect |

### Grid

Columns of the same width. They follow the width of the Grid, and each line is as tall as its tallest component.

| Property | Default | What it does |
|---|---|---|
| `columns` | `2` | How many columns |
| `spacing` | `10` | Space between the columns |
| `run_spacing` | `10` | Space between the lines |

Each component in a Grid also has `column_span` (`1`): how many columns it takes.

A Grid needs a limited width. Inside a Row, turn on its `expand` or set its `width`.

### Stack

Components one over the other: the last one in the tree is on top. Drop a component where you want it, and drag it to move it.

| Property | Default | What it does |
|---|---|---|
| `width` | `300` | Fixed width |
| `height` | `200` | Fixed height. What passes the edge is cut |

Each component in a Stack also has `left`, `top`, `right` and `bottom` (auto): the distance to each edge. With `right` and `bottom` it follows that corner when the Stack grows. With `left` and `right` together, it takes the width between them.

Use a Stack for things that overlap, such as a badge over an image. For the rest of the form, the other containers adapt better to the size of the window.

### FormView

The place where another form of the app appears. See [Forms in the same window](#forms-in-the-same-window). A new one has `expand` on.

| Property | Default | What it does |
|---|---|---|
| `form` | empty | The form it shows first. The list has the ones in the same folder. In your code it is the form itself, or `None` |

### TabView

A new one has two tabs. In the designer:

- **Show a tab:** click it. This does not change the form.
- **Add:** right-click the TabView or a tab and choose **Add tab**.
- **Rename:** change its `label`.
- **Reorder:** select the tab and press ++alt+up++ or ++alt+down++.
- **Delete:** select the tab and press ++delete++. A TabView always keeps one.

| Property | Default | What it does |
|---|---|---|
| `selected_index` | `0` | The tab the app opens with. The first is 0. In your code it is the tab on screen |

The page is as tall as its content. With a `height`, or with `expand` in a Column, it takes that height.

```python
self.tabview1.selected_index = 1
```

Event: `on_change` (the user chose another tab; a change made by your code does not call it).

### Tab

One page of a TabView. It arranges its components as a Column does. It has only these properties.

| Property | Default | What it does |
|---|---|---|
| `label` | `Tab` | Text of the tab |
| `spacing` | `10` | Space between the components |
| `alignment` | `start` | Vertical position: `start`, `center`, `end`, `space_between`, `space_around` or `space_evenly` |
| `horizontal_alignment` | `start` | Horizontal position: `start`, `center`, `end` or `stretch` |
| `padding` | `10` | Space between the edge of the page and its content |
| `bgcolor` | auto | Background color |
| `disabled` | off | What is in the page cannot be used |
| `scroll` | off | Show a scroll bar when the content does not fit |

### Label

| Property | Default | What it does |
|---|---|---|
| `value` | `Label` | The text |
| `size` | `14` | Size of the text |
| `text_align` | `start` | Position of the text in the width of the Label: `start`, `center` or `end` |
| `max_lines` | auto | A longer text is cut and ends with "…" |

### Button

| Property | Default | What it does |
|---|---|---|
| `text` | `Button` | Text on the button |
| `icon` | empty | An icon before the text. Without a text, the button shows only the icon: give it a `tooltip` that says what it does |
| `shortcut` | empty | Keys that click the button, such as `Ctrl+N` or `F2`. See [Menus and shortcuts](#menus-and-shortcuts) |
| `size` | auto | Size of the text |
| `autofocus` | off | The button has the keyboard focus when the form opens |
| `default` | off | Enter in a text field clicks this button, unless the field has its own event for Enter |
| `cancel` | off | Esc clicks this button |
| `result` | empty | In a Dialog, a click closes it with this text as the result |

Event: `on_click`.

### TextField

| Property | Default | What it does |
|---|---|---|
| `value` | empty | The text in the field, including what the user typed |
| `label` | empty | Title of the field |
| `hint` | empty | Hint shown while the field is empty |
| `mask` | empty | The format of the text, such as `00000-000`. See below |
| `password` | off | Hide what is typed |
| `read_only` | off | The user can select and copy the text, but not change it |
| `max_length` | auto | How many characters fit. A counter shows below the field |
| `size` | auto | Size of the text |
| `text_align` | `start` | Position of the text in the field: `start`, `center` or `end` |
| `autofocus` | off | The field has the keyboard focus when the form opens |

Events: `on_change`, `on_submit` (the user pressed ++enter++), `on_focus` and `on_blur` (the field got or lost the keyboard focus).

**Masks.** With a `mask`, the user types only the letters and the digits, and the field writes the punctuation. The button next to `mask` offers some ready ones.

| In the mask | The user types |
|---|---|
| `0` | A digit |
| `L` | A letter |
| `A` | A letter or a digit |
| &#124; | Separates two masks: the field uses the first one where the text fits |

Anything else is punctuation. For example, `(000) 000-0000` is a phone number of the United States. The letters become capitals.

With a mask, `value` has no punctuation, so that your app can search and compare it. `text` is what the field shows, and `valid` is `False` while the text is incomplete:

```python
if not self.phone.valid:
    show_message("Check the phone number")
```

Your code can assign `value` with or without the punctuation. A mask checks the format, not whether the document or the phone number exists.

### TextArea

A text with several lines: ++enter++ starts a new one.

| Property | Default | What it does |
|---|---|---|
| `value` | empty | The text, including what the user typed |
| `label` | empty | Title of the field |
| `hint` | empty | Hint shown while the field is empty |
| `lines` | `3` | How many lines it has at first. It grows with the text |
| `read_only` | off | The user can select and copy the text, but not change it |
| `max_length` | auto | How many characters fit. A counter shows below the field |
| `size` | auto | Size of the text |
| `text_align` | `start` | Position of the text in the field: `start`, `center` or `end` |
| `autofocus` | off | The field has the keyboard focus when the form opens |

With a `height`, or with `expand` in a Column, it takes that height instead of `lines`, and a long text scrolls.

Events: `on_change`, `on_focus` and `on_blur`.

### CheckBox

| Property | Default | What it does |
|---|---|---|
| `value` | off | Checked or not: `True` or `False` in your code |
| `label` | `CheckBox` | Text next to the box. A click on it also checks the box |
| `size` | auto | Size of the text |
| `autofocus` | off | It has the keyboard focus when the form opens |

A long label stays on one line and can pass the edge. For a longer text, leave `label` empty and put a Label next to the CheckBox, in a Row.

Events: `on_change`, `on_focus` and `on_blur`.

### Select

The user chooses one text from a list.

| Property | Default | What it does |
|---|---|---|
| `options` | empty | The texts of the list, all different. The button opens a box where you write one on each line, or all of them in one line with commas |
| `value` | auto | The chosen option. While nothing is chosen, it is `None` in your code |
| `label` | empty | Title of the field |
| `hint` | empty | Hint shown while nothing is chosen |
| `size` | auto | Size of the text |
| `search` | off | Clicking the field opens a window to search the options, instead of a menu |
| `autofocus` | off | It has the keyboard focus when the form opens |

Your code can change the list while the app runs. If the chosen option is not in the new list, nothing stays chosen:

```python
self.state.options = ["SP", "RJ"]
self.state.value = "SP"
```

To choose records of a database, assign a `dict` with the text of each value. `value` is then the key, such as the id of a supplier, and `text` is what the field shows. Two suppliers can have the same name:

```python
self.supplier.options = {s.id: s.name for s in suppliers}
self.supplier.value = bill.supplier_id
```

With `search`, the field opens a window where the user writes a part of the text, without accents or capitals, and chooses with the arrows and ++enter++, or with the mouse. **Clear** leaves nothing chosen. Use it for a long list.

Events: `on_change`, `on_focus` and `on_blur`.

### RadioGroup

The user chooses one of a few options, all of them in sight. For a long list, use a [Select](#select).

| Property | Default | What it does |
|---|---|---|
| `options` | empty | The texts of the options, all different. The button opens a box where you write one on each line, or all of them in one line with commas |
| `value` | auto | The chosen option. While nothing is chosen, it is `None` in your code |
| `label` | empty | Title of the group |
| `horizontal` | off | The options are side by side, and continue on the next line when they do not fit |
| `size` | auto | Size of the text |
| `autofocus` | off | It has the keyboard focus when the form opens |

In your code, `options`, `value` and `text` work as in a Select, also with a `dict`:

```python
self.kind.options = {"pay": "To pay", "receive": "To receive"}
self.kind.value = "pay"
```

The arrows go from one option to the next, and choose it. Event: `on_change`.

### DatePicker

The user types a date, or chooses it in a calendar with the button of the field.

| Property | Default | What it does |
|---|---|---|
| `value` | auto | The date. While the field is empty, it is `None` in your code |
| `label` | empty | Title of the field |
| `hint` | empty | Hint shown while the field is empty. Without one, the field shows the format, such as `dd/mm/yyyy` |
| `size` | auto | Size of the text |
| `min_date` | auto | The user cannot choose a date before this one |
| `max_date` | auto | The user cannot choose a date after this one |
| `read_only` | off | The user can select and copy the date, but not change it |
| `autofocus` | off | It has the keyboard focus when the form opens |

The format and the language of the calendar are the ones of the Windows where the app runs: the same date is `31/12/2026` in Brazil and `12/31/2026` in the United States. The user can leave the separators out: `31122026` is a date too. In the Object Inspector, write the dates as `2026-12-31`.

In your code, the dates are `datetime.date` values:

```python
from datetime import date, timedelta

self.due_date.value = date.today() + timedelta(days=30)
```

When the text is not a date, or is out of the limits, the field turns red, `value` is `None` and `valid` is `False`. Check it before you save:

```python
if not self.due_date.valid:
    show_message("Check the due date")
```

Events: `on_change`, `on_focus` and `on_blur`. The first one happens when the date changes: on Enter, when the user leaves the field, or with the calendar.

### NumberField

The user types a number: an amount of money, a quantity, a percentage.

| Property | Default | What it does |
|---|---|---|
| `value` | auto | The number. While the field is empty, it is `None` in your code |
| `label` | empty | Title of the field |
| `hint` | empty | Hint shown while the field is empty |
| `prefix` | empty | Text before the number, such as `R$ ` |
| `suffix` | empty | Text after the number, such as ` %` |
| `size` | auto | Size of the text |
| `text_align` | `end` | Position of the text: `start`, `center` or `end` |
| `decimals` | `2` | How many digits after the decimal separator. Use `0` for a quantity |
| `thousands` | on | Separates the thousands, as in `1,234` |
| `min_value` | auto | The user cannot type a smaller number |
| `max_value` | auto | The user cannot type a larger number |
| `read_only` | off | The user can select and copy the number, but not change it |
| `autofocus` | off | It has the keyboard focus when the form opens |

The separators are the ones of the Windows where the app runs: the same number is `1.234,50` in Brazil and `1,234.50` in the United States. The user can leave out the ones of the thousands. In the Object Inspector, write the numbers with a dot, as in `1234.50`.

In your code, the numbers are `Decimal` values, which add up cents without the small errors of a `float`:

```python
self.total.value = self.price.value * self.quantity.value
```

You can also assign an `int` or a `float`. The field rounds what you assign to its `decimals`.

When the text is not a number, or is out of the limits, the field turns red, `value` is `None` and `valid` is `False`. So does a text that could be two numbers: where the decimal separator is a comma, `12.50` is not accepted.

```python
if not self.price.valid:
    show_message("Check the price")
```

Events: `on_change`, `on_focus` and `on_blur`. The first one happens when the number changes: on Enter, or when the user leaves the field.

### Image

| Property | Default | What it does |
|---|---|---|
| `src` | empty | A file inside `src/assets`, such as `logo.png` or `icons/save.svg` |
| `fit` | `contain` | How it fills its `width` and `height`: `contain` shows all of it, `cover` fills the space and cuts what is left over, `fill` stretches it and `none` keeps its size |

The button next to `src` shows the images of `src/assets`. **Add image…** copies one from your computer to that folder.

Write in `semantics_label` what the image shows. A screen reader skips an image without it, which is right for a decoration.

Your code can also use a full path or a web address. The designer does not open those: it shows an icon with the name.

### Table

Rows of data that your code fills.

| Property | Default | What it does |
|---|---|---|
| `columns` | empty | The title, the width, the alignment and the format of each column. The columns without a width share the free space |
| `height` | `240` | Fixed height. The rows scroll inside it, and the header stays |
| `autofocus` | off | The table has the keyboard focus when the form opens |
| `multi_select` | off | A check box in each row, to choose many |
| `page_size` | `0` | How many rows a page has. With 0 there are no pages |

Give it all the rows at once, with one value for each column:

```python
self.customers.rows = [["Ana", 30], ["Bia", 25]]
```

The format of a column can be `text`, `number` or `date`. Numbers and dates are shown as Windows writes them, such as 1,234.50. A number has two decimals, unless you give the column another number of them. Dates and numbers in a text, such as `"2026-12-31"`, work too.

To change one of them, change your own list and assign it to `rows` again. The rows that are the same are not drawn again.

`selected_index` is the number of the selected row, from 0, or `None`. Your code can also set it.

A click on the title of a column sorts the rows, and another click turns the order around. It changes only what the user sees: the number of a row is always the one it has in the list you gave. So this is right in any order and on any page:

```python
bill = self.bills[event.data]
```

To highlight some rows, give `row_color` a function. It gets a row and returns the color of its text, or `None`:

```python
self.table.row_color = lambda row: "error" if row[1] < date.today() else None
```

It runs when you assign `rows` or `row_color`.

With `multi_select`, `checked_rows` has the numbers of the rows with a check mark. Your code can also set it. The box in the header checks the rows of the page, and the space bar checks the selected row. Assigning `rows` clears the marks.

Events: `on_select`, when the user goes to another row, and `on_open`, for a double click or Enter. In both, `event.data` is the number of the row. In `on_check`, when the marks change, it has the numbers of all the rows with one. The arrows, Page Up, Page Down, Home and End move the selection, also to another page.

When the columns do not fit, the table scrolls sideways. In a Row, a Table needs a `width` or `expand`.

!!! note
    Without pages, a table draws all its rows. With 5,000 of them, the first time takes a few seconds. With a `page_size` of 50, it is immediate.

### ProgressBar

How much of a job is done.

| Property | Default | What it does |
|---|---|---|
| `value` | `0` | How much is done, from 0 to `max` |
| `max` | `100` | The `value` of a full bar, 1 or more |
| `indeterminate` | off | The bar moves all the time, for a job with no known end |
| `color` | auto | Color of the part that is done. `bgcolor` is the color of the rest |
| `border_radius` | `3` | How round the corners are |
| `semantics_label` | empty | What a screen reader says the bar is about |

It is 200 wide and 6 high, unless you set `width` or `height`. Change it while the work goes on, in a normal `def` method, so the window does not freeze:

```python
def export_click(self, event):
    self.progress.max = len(self.bills)
    for number, bill in enumerate(self.bills, 1):
        export(bill)
        self.progress.value = number
```

### Chart

Bars, lines or a pie, from the numbers of your code.

| Property | Default | What it does |
|---|---|---|
| `kind` | `bar` | `bar`, `line` or `pie` |
| `series` | empty | The names of what you compare, such as `Income` and `Expenses`. The button opens a box where you write one on each line, or all of them in one line with commas |
| `legend` | on | Shows the names and their colors below the chart |
| `height` | `240` | Fixed height |
| `semantics_label` | empty | What a screen reader says about the chart, such as `Income and expenses by month` |

The app needs a library to draw it: open **Project > Project Settings…**, check **Charts** on the **Libraries** tab and save.

Assign the data to `rows`. Each row has a label, and then a number for each of the series, in the same order:

```python
self.chart.rows = [
    ["Jan", 1200, 800],
    ["Feb", 1900, 950],
    ["Mar", 900, None],
]
```

`None` is a missing number: there is no bar, and a line goes on to the next point. With only one number in each row, `series` can be empty. A label can also be a date. The designer shows sample data.

With the mouse over a bar or a point, the chart shows its value. In a pie, each row is a slice with its part of the total, and the mouse over it shows the value. A pie uses only the first number of each row, and none can be negative.

When there are many rows, the chart shows only the labels that fit. The scale always includes zero. In a Row, a Chart needs a `width` or `expand`.

### MenuBar

The main menu, at the top of a Form. A new one has a menu with one item. See [Menus and shortcuts](#menus-and-shortcuts).

| Property | Default | What it does |
|---|---|---|
| `bgcolor` | auto | Background color |
| `disabled` | off | None of its menus opens |
| `visible` | on | Off hides the bar |

### Menu

A list of items that opens from a MenuBar, a ContextMenu or another Menu.

| Property | Default | What it does |
|---|---|---|
| `text` | `Menu` | Text of the menu |
| `icon` | empty | An icon before the text |
| `disabled` | off | The menu does not open, and the shortcuts of its items do nothing |
| `visible` | on | Off hides the menu |

### MenuItem

A command in a menu.

| Property | Default | What it does |
|---|---|---|
| `text` | `Item` | Text of the item |
| `icon` | empty | An icon before the text |
| `shortcut` | empty | Keys that click the item, such as `Ctrl+N` or `F2`. The menu shows them beside the text |
| `checked` | off | A check mark in the place of the icon. A click does not change it: your code does |
| `disabled` | off | It cannot be clicked, and its shortcut does nothing |
| `visible` | on | Off hides the item |

Event: `on_click`.

```python
def on_show_paid_item_click(self, event):
    self.show_paid_item.checked = not self.show_paid_item.checked
```

### Separator

A line between the items of a menu or the components of a ToolBar or a StatusBar.

| Property | Default | What it does |
|---|---|---|
| `visible` | on | Off hides the line |

### ContextMenu

The menu of the right button. It appears only in the Component Tree: right-click it there to add items, menus and separators. Then choose it in the `context_menu` of the components that open it.

In a Table, the right button selects the row under the mouse before the menu opens, so `selected_index` is that row. The text fields keep the menu of Windows, with Copy and Paste.

### ToolBar

A Row for the buttons used most. The buttons in it have no background. At the start of a Form, it touches the borders of the window.

| Property | Default | What it does |
|---|---|---|
| `spacing` | `4` | Space between the components |
| `padding` | `4` | Space between the edge of the bar and its components |

### StatusBar

A Row at the bottom of the window, for short messages. A form has only one, and it is always the last component. Right-click it to add a Label, a ProgressBar or a Separator.

| Property | Default | What it does |
|---|---|---|
| `spacing` | `10` | Space between the components |
| `padding` | `6` | Space between the edge of the bar and its components |

A new one has a Label. Change its text to say what happened:

```python
self.status.value = f"{len(self.bills)} bills"
```

To push a component to the right, turn on `expand` in the Label before it.

## Menus and shortcuts

1. Add a **MenuBar** from **Components**. It goes to the top of the form.
2. Right-click a menu, on the form or in the **Component Tree**, and choose **Add item**, **Add submenu** or **Add separator**. For another menu in the bar, right-click the bar and choose **Add menu**.
3. Select an item and fill in its `text`, `icon` and `shortcut`. The button beside `icon` shows the icons, and the one beside `shortcut` reads the keys you press.
4. With the item selected in the tree, press ++enter++ to write its method. Its **Events** tab does the same.

The form shows only the names of the menus. To see them open, use the [Preview](#try-the-form).

To run the same command from the menu, the tool bar and the right button, choose the same method in the **Events** tab of each one:

```python
def on_delete_bill(self, event):
    row = self.bills_table.selected_index
    if row is not None:
        del self.bills[row]
        self.bills_table.rows = self.bills
```

About the shortcuts:

- A letter or a number needs ++ctrl++ or ++alt++, but not both: together they are the ++alt-graph++ of some keyboards. ++f1++ to ++f12++ work alone.
- ++insert++ and ++delete++ work only when a Table has the keyboard focus. In a text field, they edit the text.
- Windows keeps ++ctrl+a++, ++ctrl+c++, ++ctrl+v++, ++ctrl+x++, ++ctrl+y++, ++ctrl+z++ and ++alt+f4++.
- While a dialog is open, only its own shortcuts work.
- With a [FormView](#formview), the form in sight comes first, and then the main form. The menu of the main form stays when the form in sight changes.

## New forms

Choose **File > New Form** and type a name in `snake_case`, such as `customer_form`. The Studio creates its files in `src/forms`.

!!! note
    The app opens the form that `src/main.py` runs. From it, your code can open [dialogs](#dialogs). To go from one screen to another, see [Forms in the same window](#forms-in-the-same-window).

## Forms in the same window

An app can have many forms and show them in the same place, without opening other windows. The main form keeps the navigation, and a **FormView** has the place of the others.

1. Create each form with **File > New Form**.
2. Put a FormView in the main form. Choose its first form in `form`, or leave it empty.
3. Change the form in your code:

```python
from .bills import Bills
from .customers import Customers


class MainWindow(MainWindowUI):
    def on_main_window_load(self, event):
        self.bills = Bills()
        self.customers = Customers()
        self.screen.form = self.bills

    def on_customers_button_click(self, event):
        self.screen.form = self.customers
```

A form that your code keeps, such as `self.customers`, comes back as the user left it. To start from the beginning, make another one: `self.screen.form = Customers()`.

Inside a form, `self.parent_form` is the form around it. A list can open the form that edits one of its rows:

```python
def on_table1_open(self, event):
    self.parent_form.screen.form = BillEdit(self.bills[event.data])
```

`self.close()` takes the form out of the FormView. It does not close the window.

The events of a form inside another one:

- `on_load` runs once, when the form appears for the first time.
- `on_show` runs each time it appears. Use it to read the data again.
- `on_close` runs when the user closes the **window**. If it returns `False`, the window stays open and shows that form. The app asks the form in sight, the ones your code keeps and, last, the main form.

They wait until `on_load` of the main form ends. If it repeats something forever, start that with `asyncio.create_task`.

Enter and Esc click the `default` and the `cancel` button of the form in sight. If it has none, they click the ones of the main form.

For one form in each tab, put a FormView in each Tab. Each form is made when its tab opens for the first time.

## Dialogs

Choose **File > New Dialog** and type a name, such as `edit_customer`. The new dialog has an OK and a Cancel button. Add the fields to its column.

Your code creates the dialog, fills it, shows it and reads it:

```python
from .edit_customer import EditCustomer
from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):
    def on_load(self, event):
        self.data = [["Ana", "Recife"], ["Bia", "Natal"]]
        self.customers.rows = self.data

    def on_customers_open(self, event):
        customer = self.data[event.data]
        dialog = EditCustomer()
        dialog.name_field.value, dialog.city_field.value = customer
        if dialog.show() == "ok":
            customer[:] = [dialog.name_field.value, dialog.city_field.value]
            self.customers.rows = self.data
```

`show()` waits until the dialog closes. Then it returns the `result` of the button that closed it, or `None` for Cancel and Esc. A click outside the dialog does nothing.

In an `async def` method, write `await dialog.show_async()` instead.

### Check what was typed

Clear the `result` of the OK button, and close the dialog in its click event:

```python
from pydei.runtime import show_message

from .edit_customer_ui import EditCustomerUI


class EditCustomer(EditCustomerUI):
    def on_ok_button_click(self, event):
        if self.name_field.value:
            self.close("ok")
        else:
            show_message("Type a name")
```

`close()` takes any value, such as a number or a list, and `show()` returns it.

### Put the cursor in a field

`focus()` puts the cursor in a component, as a click does:

```python
self.password.focus()
```

It works in a TextField, TextArea, NumberField, DatePicker, Select, Button and Table that is on the screen: call it in `on_show`, not in `on_load`. For the field that has the cursor when the form opens, turn on its `autofocus` instead.

### Messages and questions

```python
from pydei.runtime import confirm, show_message

show_message("Saved")
if confirm("Delete Ana?", "Customers"):
    ...
```

The second text is the title. `confirm` returns `True` for OK, and `False` for Cancel or Esc. In an `async def` method, use `await show_message_async(...)` and `await confirm_async(...)`.

### Files and folders

These functions open the windows of Windows and return a `Path`, or `None` when the user cancels:

```python
from pydei.runtime import choose_folder, open_file, open_files, save_file


def on_attach_button_click(self, event):
    path = open_file("Attach a bill", types=["pdf", "png"])
    if path is not None:
        self.path_field.value = str(path)


def on_save_button_click(self, event):
    path = save_file("bill.pdf", title="Save the bill")
    if path is not None:
        path.write_bytes(self.make_pdf())
```

| Function | What it asks for |
|---|---|
| `open_file(title, types, folder)` | A file that exists |
| `open_files(title, types, folder)` | One or more files. It returns a list, which is empty when the user cancels |
| `save_file(name, title, folder)` | Where to save a file. `name` is the suggestion |
| `choose_folder(title, folder)` | A folder |

- All the arguments are optional. Give a `title`: without one, some of the windows have a title in English.
- `types` are the extensions to show. `folder` is where the window starts.
- `save_file` only returns the path, and your code writes the file. It asks before replacing one, and adds the extension of `name` when the user types none.
- In an `async def` method, use `await open_file_async(...)`, and the same for the others.

To open the file in its own program, use `os.startfile(path)`.
