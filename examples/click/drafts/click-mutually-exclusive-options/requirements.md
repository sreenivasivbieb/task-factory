# Mutually exclusive option groups

Allow a command to declare sets of options of which at most one may be given
explicitly, with an optional "exactly one is required" mode. The work lives in
`src/click/core.py` (`Option`, `Command.parse_args`) and the new class is
exported from `src/click/__init__.py`. `@click.option(...)` already forwards
keyword arguments to `click.Option`, so the new keyword must work through it.

## New public API

### `click.MutuallyExclusiveGroup(required=False)`

- New class defined in `click.core` and importable as
  `click.MutuallyExclusiveGroup` (and `click.core.MutuallyExclusiveGroup`).
- Constructor: `MutuallyExclusiveGroup(required: bool = False)`; the value is
  stored on the public attribute `required`.
- A group has no name; membership is by object identity — two different
  instances are two different groups, even with equal settings.

### `click.Option(..., mutually_exclusive=None)`

- New keyword parameter `mutually_exclusive: MutuallyExclusiveGroup | None =
  None`, stored on the public attribute `Option.mutually_exclusive`.
- Passing anything that is not `None` and not a `MutuallyExclusiveGroup`
  instance raises `TypeError` from the constructor.
- Only options support it; `click.Argument` does not accept the keyword.

## Behaviour

An option counts as **explicitly given** when, after parsing,
`ctx.get_parameter_source(option.name)` is `ParameterSource.COMMANDLINE` or
`ParameterSource.ENVIRONMENT`. Values coming from `default`, `default_map` or
a prompt do **not** count.

After all parameters of a command have been processed (in
`Command.parse_args`, before the "unexpected extra argument" check), every
group used by the command's options is checked, groups in the order their
first member appears in the command's parameters:

1. If two or more members of a group were explicitly given, raise
   `click.UsageError` (exit code 2, usage line printed) with the message
   `Options {names} are mutually exclusive.` where `{names}` lists only the
   explicitly given members, in parameter declaration order, as
   `A and B` for two and `A, B and C` for three or more.
2. Otherwise, if the group has `required=True` and none of its members was
   explicitly given, raise `click.UsageError` with the message
   `One of the options {names} is required.` where `{names}` lists **all**
   members of the group, in declaration order, joined with `", "`.

Each option is displayed by its first declared option string (`opts[0]`, e.g.
`-j` for `click.option("-j", "--json")`).

The check is skipped entirely when `ctx.resilient_parsing` is true (e.g.
during shell completion). Eager options such as `--help` keep working since
they exit before the check. A single option, or options from different groups,
used together are fine. A group may contain flags, valued options, and
options with `envvar`s.
