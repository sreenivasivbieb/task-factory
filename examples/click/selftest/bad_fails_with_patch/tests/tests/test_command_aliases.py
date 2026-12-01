import pytest

import click
from click.shell_completion import ShellComplete


def _make_cli():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["rm", "delete"])
    @click.pass_context
    def remove(ctx):
        """Remove things."""
        click.echo(f"remove:{ctx.info_name}:{ctx.parent.invoked_subcommand}")

    @cli.command()
    def show():
        """Show things."""
        click.echo("show")

    return cli


def test_aliases_default_is_empty_list():
    cmd = click.Command("x")
    assert cmd.aliases == []
    assert isinstance(cmd.aliases, list)


def test_aliases_order_kept_and_deduplicated():
    cmd = click.Command("x", aliases=("rm", "del", "rm", "erase", "del"))
    assert cmd.aliases == ["rm", "del", "rm", "erase"]
    assert isinstance(cmd.aliases, list)


def test_aliases_string_rejected():
    assert click.Command("x", aliases=["rm"]).aliases == ["rm"]
    with pytest.raises(TypeError):
        click.Command("x", aliases="rm")


@pytest.mark.parametrize("bad", [[""], ["ok", 3], [None]])
def test_aliases_invalid_items_rejected(bad):
    with pytest.raises(ValueError):
        click.Command("x", aliases=bad)


@pytest.mark.parametrize("alias", ["rm", "delete"])
def test_invoke_via_alias_uses_registered_name(runner, alias):
    cli = _make_cli()
    result = runner.invoke(cli, [alias])
    assert result.exit_code == 0, result.output
    assert result.output == "remove:remove:remove\n"


def test_invoke_via_registered_name(runner):
    result = runner.invoke(_make_cli(), ["remove"])
    assert result.exit_code == 0
    assert result.output == "remove:remove:remove\n"


def test_unknown_name_still_fails(runner):
    result = runner.invoke(_make_cli(), ["rmx"])
    assert result.exit_code == 2
    assert "No such command 'rmx'" in result.output


def test_get_command_and_resolve_alias():
    cli = _make_cli()
    ctx = click.Context(cli)
    assert cli.get_command(ctx, "rm") is cli.commands["remove"]
    assert cli.get_command(ctx, "delete") is cli.commands["remove"]
    assert cli.get_command(ctx, "remove") is cli.commands["remove"]
    assert cli.get_command(ctx, "nope") is None
    assert cli.resolve_alias("rm") == "remove"
    assert cli.resolve_alias("delete") == "remove"
    assert cli.resolve_alias("remove") is None
    assert cli.resolve_alias("show") is None
    assert cli.resolve_alias("nope") is None


def test_list_commands_excludes_aliases():
    cli = _make_cli()
    assert cli.list_commands(click.Context(cli)) == ["remove", "show"]


def test_alias_registered_under_custom_name(runner):
    @click.group()
    def cli():
        pass

    @click.command(aliases=["ls"])
    @click.pass_context
    def listing(ctx):
        click.echo(ctx.info_name)

    cli.add_command(listing, "list")
    assert cli.resolve_alias("ls") == "list"
    result = runner.invoke(cli, ["ls"])
    assert result.output == "list\n"


def test_help_lists_aliases(runner):
    result = runner.invoke(_make_cli(), ["--help"])
    assert result.exit_code == 0
    lines = result.output.splitlines()
    remove_line = next(line for line in lines if "Remove things." in line)
    assert remove_line.split()[:3] == ["remove", "(rm,", "delete)"]
    assert "remove (rm, delete)" in remove_line
    show_line = next(line for line in lines if "Show things." in line)
    assert show_line.split()[0] == "show"
    assert "(" not in show_line


def test_hidden_command_alias_hidden(runner):
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["sec"], hidden=True)
    def secret():
        click.echo("secret")

    result = runner.invoke(cli, ["--help"])
    assert "sec" not in result.output
    assert runner.invoke(cli, ["sec"]).output == "secret\n"

    comp = ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    assert [c.value for c in comp.get_completions([], "s")] == []


def test_completion_offers_aliases():
    cli = _make_cli()
    comp = ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    values = [c.value for c in comp.get_completions([], "r")]
    assert values == ["remove", "rm"]
    items = comp.get_completions([], "de")
    assert [c.value for c in items] == ["delete"]
    assert items[0].help == "Remove things."
    all_values = [c.value for c in comp.get_completions([], "")]
    assert all_values[:4] == ["remove", "show", "rm", "delete"]


def test_alias_conflicts_with_existing_command():
    @click.group()
    def cli():
        pass

    @cli.command()
    def show():
        pass

    bad = click.Command("display", aliases=["show"])
    with pytest.raises(ValueError):
        cli.add_command(bad)
    assert "display" not in cli.commands


def test_alias_conflicts_with_existing_alias():
    @click.group()
    def cli():
        pass

    cli.add_command(click.Command("remove", aliases=["rm"]))
    with pytest.raises(ValueError):
        cli.add_command(click.Command("rmdir", aliases=["rm"]))
    assert "rmdir" not in cli.commands


def test_name_conflicts_with_existing_alias():
    @click.group()
    def cli():
        pass

    cli.add_command(click.Command("remove", aliases=["rm"]))
    with pytest.raises(ValueError):
        cli.add_command(click.Command("rm"))
    assert list(cli.commands) == ["remove"]


def test_replacing_same_name_is_allowed():
    @click.group()
    def cli():
        pass

    cli.add_command(click.Command("remove", aliases=["rm"]))
    new = click.Command("remove", aliases=["rm", "del"])
    cli.add_command(new)
    assert cli.commands["remove"] is new
    assert cli.resolve_alias("del") == "remove"


def test_alias_in_chain_group(runner):
    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        pass

    @cli.command(aliases=["a"])
    @click.pass_context
    def alpha(ctx):
        click.echo(f"alpha:{ctx.info_name}")

    @cli.command(aliases=["b"])
    def beta():
        click.echo("beta")

    result = runner.invoke(cli, ["a", "b", "alpha"])
    assert result.exit_code == 0, result.output
    assert result.output == "alpha:alpha\nbeta\nalpha:alpha\n"


def test_nested_group_alias(runner):
    @click.group()
    def cli():
        pass

    @cli.group(aliases=["db"])
    def database():
        pass

    @database.command(aliases=["up"])
    def upgrade():
        click.echo("upgraded")

    result = runner.invoke(cli, ["db", "up"])
    assert result.exit_code == 0, result.output
    assert result.output == "upgraded\n"


def test_alias_with_token_normalize_func(runner):
    @click.group(context_settings={"token_normalize_func": str.lower})
    def cli():
        pass

    @cli.command(aliases=["rm"])
    @click.pass_context
    def remove(ctx):
        click.echo(ctx.info_name)

    result = runner.invoke(cli, ["RM"])
    assert result.exit_code == 0, result.output
    assert result.output == "remove\n"
