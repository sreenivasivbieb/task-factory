# Parameter callback pipelines

Click parameters accept a single `callback(ctx, param, value)` that post-
processes the converted value. Real CLIs often need several independent steps
(expand `~`, resolve, validate existence, ...). Allow `callback=` to be a list
or tuple of callbacks that run as a pipeline. The work lives in
`src/click/core.py` (`Parameter.__init__` and parameter value processing);
`@click.option` / `@click.argument` already forward keyword arguments.

## New / changed public API

`click.Parameter.__init__` (thus `click.Option`, `click.Argument`,
`@click.option`, `@click.argument`) accepts for `callback`:

- `None` (default) — no callback;
- a single callable — exactly as today;
- a `list` or `tuple` of callables — a pipeline.

New public attribute `Parameter.callbacks: tuple[Callable, ...]`, holding the
callbacks in the order they run:

| `callback=` given | `callbacks` | `callback` attribute |
| --- | --- | --- |
| `None` | `()` | `None` |
| `f` | `(f,)` | `f` (the same object) |
| `[]` or `()` | `()` | `None` |
| `[f]` | `(f,)` | `f` (the same object) |
| `[f, g, ...]` (2+) | `(f, g, ...)` | a new callable that runs the pipeline |

The sequence is copied at construction: mutating the original list afterwards
does not affect the parameter.

Errors (`TypeError` from the constructor):

- `callback` is not `None`, not callable, and not a `list`/`tuple`
  (e.g. a string or an int);
- any element of a `list`/`tuple` `callback` is not callable.

## Behaviour

- Each callback is called as `f(ctx, param, value)` where `value` is the
  return value of the previous callback (the first receives the converted
  value). The pipeline's result is the last callback's return value, which
  becomes the parameter value.
- Callbacks run in list order. If one raises (e.g. `click.BadParameter`), the
  remaining callbacks are not called and the error propagates exactly as with
  a single callback (usage error, exit code 2, the message mentions the
  parameter).
- The pipeline runs everywhere a single callback runs today: for values from
  the command line, environment, `default_map` and defaults, and for
  boolean flags that were not given (which receive `False`). When no value is
  given for a non-flag parameter, the first callback receives `None`.
- `ctx.params` already contains the values of parameters processed earlier,
  as with single callbacks.
