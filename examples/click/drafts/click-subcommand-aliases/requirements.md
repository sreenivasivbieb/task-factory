# Subcommand aliases for click commands and groups

Add support for alternative names ("aliases") of subcommands, so that a
`click.Group` dispatches `cli rm` and `cli delete` to the same command as
`cli remove`. The work lives in `src/click/core.py` (`Command`, `Group`);
the `@click.command` / `@click.group` / `Group.command` decorators already
forward extra keyword arguments to the class, so `aliases=` must work through
them unchanged.

## New public API

### `click.Command(..., aliases=None)`

- New keyword parameter `aliases: Sequence[str] | None = None` on
  `click.Command.__init__` (and therefore on `click.Group`, and accepted by
  `@click.command(...)`, `@click.group(...)`, `@group.command(...)`).
- Stored on the new public attribute `Command.aliases`, always a `list[str]`:
  - `None` (the default) gives `[]`.
  - Declaration order is kept; duplicate aliases are dropped, keeping the
    first occurrence (`["rm", "del", "rm"]` -> `["rm", "del"]`).
- Errors, raised from the constructor:
  - passing a plain `str` (e.g. `aliases="rm"`) raises `TypeError`;
  - any element that is not a `str`, or is the empty string, raises
    `ValueError`.

### `click.Group.resolve_alias(cmd_name: str) -> str | None`

- New public method. Returns the *registered* name (the key in
  `Group.commands`) of the command that lists `cmd_name` in its `aliases`.
- Returns `None` when no registered command declares that alias, and also
  returns `None` when `cmd_name` is itself a registered command name (a real
  name is never treated as an alias).

### Changed behaviour

- `Group.get_command(ctx, name)` returns the command registered under `name`
  if there is one; otherwise it returns the command whose `aliases` contain
  `name`; otherwise `None`.
- Invoking a group with an alias runs the aliased command. During dispatch
  (`Group.resolve_command`) the alias is replaced by the registered name, so
  `ctx.invoked_subcommand` on the group's context and `info_name` of the
  subcommand's context are the **registered name**, not the alias. This holds
  in `chain=True` groups too. If a `token_normalize_func` is configured it is
  applied before the alias lookup exactly as it is for regular names.
- Unknown names still raise `NoSuchCommand` ("No such command ...", exit
  code 2).
- `Group.list_commands` is unchanged: it lists registered names only.
- Help output (`Group.format_commands`): a command that has aliases is listed
  in the "Commands" section as `name (alias1, alias2)` — the registered name,
  a space, then the aliases in declaration order, separated by `", "`, in
  parentheses. Commands without aliases are shown exactly as before. Hidden
  commands stay hidden, aliases included.
- Shell completion (`Group.shell_complete`): after the completions for
  registered names, an alias of every visible (non-hidden) command is offered
  as a `CompletionItem` when it starts with the incomplete value. Its help is
  the command's short help. Aliases of hidden commands are never offered.

### Conflict detection in `Group.add_command(cmd, name=None)`

Raise `ValueError` (and leave `Group.commands` unchanged) when registering
`cmd` under `name` would make a name ambiguous with *another* registered
command (a command already registered under the same `name` is being
replaced and is not compared against):

- one of `cmd.aliases` equals another registered command name;
- one of `cmd.aliases` equals an alias of another registered command;
- `name` equals an alias of another registered command.

Commands passed directly through `Group(commands=...)` are not checked.
