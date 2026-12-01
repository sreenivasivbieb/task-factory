# Group options into named sections in help output

Commands with many options are hard to scan when every option is listed in a
single "Options:" block. Add a purely visual `help_group` setting on options
that lists them under their own titled section in `--help`. Parsing is not
affected. The work lives in `src/click/core.py` (`Option`,
`Command.format_options`); `@click.option(...)` already forwards keyword
arguments, so the keyword must work through it.

## New public API

`click.Option.__init__` gets a new keyword parameter
`help_group: str | None = None`, stored on the public attribute
`Option.help_group`.

- The given string is stored with leading/trailing whitespace stripped
  (`"  Network  "` -> `"Network"`).
- `None` (the default) means the option belongs to the default section.
- Errors raised from the constructor:
  - a value that is neither `None` nor a `str` raises `TypeError`;
  - an empty or whitespace-only string raises `ValueError`.
- `click.Argument` does not accept the keyword.

## Help output (`Command.format_options`)

- Options whose `help_group` is `None` (including the automatic `--help`
  option) are written first, in the existing `Options` section, exactly as
  today. If there are none, that section is omitted.
- Then one section per distinct `help_group` value follows. The section
  heading is the `help_group` string itself (rendered by
  `HelpFormatter.section`, i.e. `"<help_group>:"`). Sections appear in the
  order in which each group's first option appears in the command's
  parameters; within a section options keep their declaration order.
- Groups are matched by exact (stripped) string, so `"Network"` and
  `"network"` are two different sections.
- Hidden options (`hidden=True`) are not listed; a group whose options are all
  hidden produces no section.
- For a `click.Group`, the "Commands" section still comes after all option
  sections.
- A command that uses no `help_group` produces exactly the same help as
  before.
