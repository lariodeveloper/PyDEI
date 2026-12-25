# Designer

The **PyDEI Designer** window is where you draw a form. To open a form, click its `.pydeiform` file in the Explorer. If the window is closed, choose **View > Designer**.

![The Designer: components and tree on the left, the form in the middle, the Object Inspector on the right](images/designer.png)

## Add and move components

- **Add:** drag a component from **Components** to the form. To find one quickly, type in the search field; ++esc++ clears it.
- **Move:** drag a component that is already on the form to another place, even into another container.
- **Select:** click it on the form or in the **Component Tree**.
- **Delete:** select it and press ++delete++.
- **Save:** press ++ctrl+s++. A `*` in the window title means there are changes to save.

!!! warning
    There is no undo in the Designer yet. Save before a big change.

## Layout

Forms have no coordinates. You place components inside containers, and the containers arrange them, so the form adapts to the size of the window.

- A **Column** puts its components one below the other.
- A **Row** puts them side by side.
- Containers go inside other containers. A Row inside a Column is the usual way to line up buttons under a field.

Turn on `expand` to make a component fill the free space of its container. It needs a container with a limited size: inside a Column with `scroll`, or a Row with `wrap`, leave it off. A Column inside another Column also needs its own `expand` on before its components can use it.

## Object Inspector

The **Properties** tab groups the properties of the selected component. A property in **bold** has been changed, and the button next to it restores the default. The **Events** tab is described in [Events](events.md).

Property names are the same ones you use in the code.

## Components

These are the components of this version. Every one except the Form also has a `name`, which you choose.

### Form

The window itself. Its name is the name of the file.

| Property | Default | What it does |
|---|---|---|
| `title` | file name | Text in the title bar |
| `width` | `800` | Width of the window when it opens |
| `height` | `600` | Height of the window when it opens |

Event: `on_load`.

### Column

| Property | Default | What it does |
|---|---|---|
| `spacing` | `10` | Space between the components |
| `alignment` | `start` | Vertical position: `start`, `center`, `end`, `space_between`, `space_around` or `space_evenly` |
| `horizontal_alignment` | `start` | Horizontal position: `start`, `center`, `end` or `stretch` |
| `expand` | off | Fill the free space of the container |
| `scroll` | off | Show a scroll bar when the content does not fit |

### Row

| Property | Default | What it does |
|---|---|---|
| `spacing` | `10` | Space between the components |
| `alignment` | `start` | Horizontal position: `start`, `center`, `end`, `space_between`, `space_around` or `space_evenly` |
| `vertical_alignment` | `center` | Vertical position: `start`, `center`, `end` or `stretch` |
| `expand` | off | Fill the free space of the container |
| `wrap` | off | Continue on the next line when the content does not fit |

### Label

| Property | Default | What it does |
|---|---|---|
| `value` | `Label` | The text |
| `size` | `14` | Size of the text |
| `bold` | off | Bold text |
| `expand` | off | Fill the free space of the container |

### Button

| Property | Default | What it does |
|---|---|---|
| `text` | `Button` | Text on the button |
| `disabled` | off | The button cannot be clicked |
| `expand` | off | Fill the free space of the container |

Event: `on_click`.

### TextField

| Property | Default | What it does |
|---|---|---|
| `value` | empty | The text in the field, including what the user typed |
| `label` | empty | Title of the field |
| `hint` | empty | Hint shown while the field is empty |
| `password` | off | Hide what is typed |
| `disabled` | off | The field cannot be edited |
| `expand` | off | Fill the free space of the container |

Events: `on_change` and `on_submit` (the user pressed ++enter++).

## New forms

Choose **File > New Form** and type a name in `snake_case`, such as `customer_form`. The Studio creates its files in `src/forms`.

!!! note
    The app opens the form that `src/main.py` runs. This version has no ready-made way to open a second form from the first one.
