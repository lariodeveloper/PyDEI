# split-bill

Splits a bill between people. It was made and debugged entirely with PyDEI Studio 0.3: the form was drawn
in the Designer, and the debugger found two errors of its first version (zero people, and saving before
splitting). Results are saved to `bills.txt`, in this folder.

Open it with `uv run pydei-studio examples/split-bill` from the root of the repository. The run
configuration **With tip** adds a tip of 10% and changes the currency.

To run it without the Studio, from this folder:

```bash
uv run python src/main.py --tip 10
```
