# `default_factory` for options and arguments

`default=` in click accepts either a value or a callable that is invoked to
produce the value, so a callable *value* (a class, an enum member factory, a
function) cannot be used as a default without wrapping tricks. Add an explicit
`default_factory` keyword whose callable is invoked to compute the default at
runtime, and whose result is used verbatim. The work lives in
`src/click/core.py` (`Parameter`, `Option`, `Argument`); `@click.option` and
`@click.argument` already forward keyword arguments, so the keyword must work
through them.

## New public API

`click.Parameter.__init__` (and therefore `click.Option`, `click.Argument`,
`@click.option`, `@click.argument`) gets a new keyword parameter
`default_factory: Callable[[], Any] | None = None`, stored on the public
attribute `Parameter.default_factory` (`None` when not given).

Errors, raised as `TypeError` from the constructor:

- `default_factory` is not `None` and not callable;
- both `default` (any explicit value, including `None`) and a non-`None`
  `default_factory` are given.

## Behaviour

- `Parameter.get_default(ctx, call=True)`: when `ctx.default_map` has no
  entry for the parameter, a parameter with a `default_factory` calls the
  factory with **no arguments** and returns its result **without calling the
  result again**, even if the result is callable. With `call=False` it returns
  the factory itself. `Option.get_default` behaves the same (the factory is
  invoked exactly once per `get_default(ctx)` call).
- Precedence is unchanged: command line, then environment variable, then
  `default_map`, then the factory. The factory is **not** invoked when the
  value comes from any of the earlier sources, nor at declaration time.
- The factory is invoked anew on every command invocation that needs the
  default (no caching). Inside it, `click.get_current_context()` returns the
  context of the command being parsed.
- The factory result goes through normal processing like any default: type
  conversion, `nargs`/`multiple` handling, and the parameter `callback`. The
  parameter source is `ParameterSource.DEFAULT`.
- A `default_factory` counts as an explicitly chosen default, exactly like an
  explicit `default=`: when several options share one destination name
  (feature switches, e.g. `click.option("--a", "fmt", flag_value="a",
  default_factory=...)` next to `click.option("--b", "fmt", flag_value="b")`)
  and none is given, the value produced by the factory wins over options that
  have no default, regardless of declaration order.
- `click.Argument`: an argument with a `default_factory` and no explicit
  `required` is **not** required (it behaves like an argument with a default,
  e.g. it is shown as `[NAME]` in the usage line). Arguments without a
  `default` and without a `default_factory` (or with `default_factory=None`)
  keep today's auto-detection and stay required.
- Prompts: an option with `prompt=True` and a `default_factory` offers the
  factory result as the prompt default.
- Help: when the default is shown (`show_default=True` or
  `Context.show_default`), an option with a `default_factory` shows
  `[default: (dynamic)]`, and the factory is **not** called to render help.
  A string `show_default` still takes precedence, and a `default_map` entry
  for the option is shown instead of `(dynamic)` (like any other default).
- `to_info_dict()` reports `"default": None` for a parameter using
  `default_factory` (no key is added).
