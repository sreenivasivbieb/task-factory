import pytest

import click


def _make_cmd(required=False):
    fmt = click.MutuallyExclusiveGroup(required=required)

    @click.command()
    @click.option("-j", "--json", is_flag=True, mutually_exclusive=fmt)
    @click.option("--yaml", is_flag=True, mutually_exclusive=fmt)
    @click.option("--csv", default=None, envvar="MX_CSV", mutually_exclusive=fmt)
    @click.option("--verbose", is_flag=True)
    def cli(json, yaml, csv, verbose):
        click.echo(f"json={json} yaml={yaml} csv={csv} verbose={verbose}")

    return cli


def test_exported():
    import click.core

    assert click.MutuallyExclusiveGroup is click.core.MutuallyExclusiveGroup


def test_group_attributes():
    assert click.MutuallyExclusiveGroup().required is False
    assert click.MutuallyExclusiveGroup(required=True).required is True


def test_option_attribute():
    group = click.MutuallyExclusiveGroup()
    opt = click.Option(["--a"], mutually_exclusive=group)
    assert opt.mutually_exclusive is group
    assert click.Option(["--b"]).mutually_exclusive is None


@pytest.mark.parametrize("bad", ["fmt", object(), True, {"--a"}])
def test_invalid_group_type(bad):
    ok = click.Option(["--ok"], mutually_exclusive=click.MutuallyExclusiveGroup())
    assert ok.mutually_exclusive is not None
    with pytest.raises(TypeError):
        click.Option(["--a"], mutually_exclusive=bad)


def test_argument_does_not_accept_keyword():
    group = click.MutuallyExclusiveGroup()
    with pytest.raises(TypeError):
        click.Argument(["x"], mutually_exclusive=group)


@pytest.mark.parametrize(
    "args, expected",
    [
        ([], "json=False yaml=False csv=None verbose=False"),
        (["--json"], "json=True yaml=False csv=None verbose=False"),
        (["--yaml", "--verbose"], "json=False yaml=True csv=None verbose=True"),
        (["--csv", "x"], "json=False yaml=False csv=x verbose=False"),
    ],
)
def test_single_or_none_ok(runner, args, expected):
    result = runner.invoke(_make_cmd(), args)
    assert result.exit_code == 0, result.output
    assert result.output == f"{expected}\n"


def test_two_options_conflict(runner):
    result = runner.invoke(_make_cmd(), ["--yaml", "--json"])
    assert result.exit_code == 2
    assert "Usage:" in result.output
    assert "Error: Options -j and --yaml are mutually exclusive." in result.output


def test_three_options_conflict(runner):
    result = runner.invoke(_make_cmd(), ["--csv", "a", "--yaml", "-j"])
    assert result.exit_code == 2
    assert (
        "Error: Options -j, --yaml and --csv are mutually exclusive." in result.output
    )


def test_envvar_counts_as_explicit(runner):
    result = runner.invoke(_make_cmd(), ["--json"], env={"MX_CSV": "z"})
    assert result.exit_code == 2
    assert "Error: Options -j and --csv are mutually exclusive." in result.output


def test_envvar_alone_ok(runner):
    result = runner.invoke(_make_cmd(), [], env={"MX_CSV": "z"})
    assert result.exit_code == 0, result.output
    assert "csv=z" in result.output


def test_default_does_not_count(runner):
    group = click.MutuallyExclusiveGroup()

    @click.command()
    @click.option("--a", default="1", mutually_exclusive=group)
    @click.option("--b", default="2", mutually_exclusive=group)
    def cli(a, b):
        click.echo(f"{a}{b}")

    result = runner.invoke(cli, ["--b", "3"])
    assert result.exit_code == 0, result.output
    assert result.output == "13\n"


def test_default_map_does_not_count(runner):
    group = click.MutuallyExclusiveGroup(required=True)

    @click.command()
    @click.option("--a", mutually_exclusive=group)
    @click.option("--b", mutually_exclusive=group)
    def cli(a, b):
        click.echo(f"{a}-{b}")

    result = runner.invoke(cli, ["--a", "x"], default_map={"b": "y"})
    assert result.exit_code == 0, result.output
    assert result.output == "x-y\n"

    result = runner.invoke(cli, [], default_map={"b": "y"})
    assert result.exit_code == 2
    assert "Error: One of the options --a, --b is required." in result.output


def test_required_group_missing(runner):
    result = runner.invoke(_make_cmd(required=True), ["--verbose"])
    assert result.exit_code == 2
    assert (
        "Error: One of the options -j, --yaml, --csv is required." in result.output
    )


def test_required_group_satisfied(runner):
    result = runner.invoke(_make_cmd(required=True), ["--yaml"])
    assert result.exit_code == 0, result.output


def test_required_group_conflict_reported_first(runner):
    result = runner.invoke(_make_cmd(required=True), ["--yaml", "--json"])
    assert result.exit_code == 2
    assert "mutually exclusive" in result.output
    assert "is required" not in result.output


def test_separate_groups_are_independent(runner):
    g1 = click.MutuallyExclusiveGroup()
    g2 = click.MutuallyExclusiveGroup()

    @click.command()
    @click.option("--a", is_flag=True, mutually_exclusive=g1)
    @click.option("--b", is_flag=True, mutually_exclusive=g1)
    @click.option("--c", is_flag=True, mutually_exclusive=g2)
    @click.option("--d", is_flag=True, mutually_exclusive=g2)
    def cli(a, b, c, d):
        click.echo("ok")

    assert runner.invoke(cli, ["--a", "--c"]).exit_code == 0
    result = runner.invoke(cli, ["--a", "--c", "--d"])
    assert result.exit_code == 2
    assert "Error: Options --c and --d are mutually exclusive." in result.output


def test_first_violated_group_in_declaration_order(runner):
    g1 = click.MutuallyExclusiveGroup()
    g2 = click.MutuallyExclusiveGroup()

    @click.command()
    @click.option("--a", is_flag=True, mutually_exclusive=g1)
    @click.option("--c", is_flag=True, mutually_exclusive=g2)
    @click.option("--b", is_flag=True, mutually_exclusive=g1)
    @click.option("--d", is_flag=True, mutually_exclusive=g2)
    def cli(a, b, c, d):
        pass

    result = runner.invoke(cli, ["--d", "--c", "--b", "--a"])
    assert "Error: Options --a and --b are mutually exclusive." in result.output


def test_equal_settings_distinct_groups(runner):
    @click.command()
    @click.option("--a", is_flag=True, mutually_exclusive=click.MutuallyExclusiveGroup())
    @click.option("--b", is_flag=True, mutually_exclusive=click.MutuallyExclusiveGroup())
    def cli(a, b):
        click.echo("ok")

    result = runner.invoke(cli, ["--a", "--b"])
    assert result.exit_code == 0, result.output


def test_repeated_same_option_ok(runner):
    group = click.MutuallyExclusiveGroup()

    @click.command()
    @click.option("--tag", multiple=True, mutually_exclusive=group)
    @click.option("--all", "all_", is_flag=True, mutually_exclusive=group)
    def cli(tag, all_):
        click.echo(",".join(tag))

    result = runner.invoke(cli, ["--tag", "a", "--tag", "b"])
    assert result.exit_code == 0, result.output
    assert result.output == "a,b\n"
    result = runner.invoke(cli, ["--tag", "a", "--all"])
    assert "Error: Options --tag and --all are mutually exclusive." in result.output


def test_help_still_works(runner):
    result = runner.invoke(_make_cmd(required=True), ["--json", "--yaml", "--help"])
    assert result.exit_code == 0
    assert "Usage:" in result.output


def test_resilient_parsing_skips_check():
    cmd = _make_cmd(required=True)
    ctx = cmd.make_context("cli", ["--json", "--yaml"], resilient_parsing=True)
    assert ctx.params["json"] is True
    assert ctx.params["yaml"] is True
    ctx = cmd.make_context("cli", [], resilient_parsing=True)
    assert ctx.params["json"] is False


def test_make_context_raises_usage_error():
    cmd = _make_cmd()
    with pytest.raises(click.UsageError) as exc_info:
        cmd.make_context("cli", ["--json", "--yaml"])
    assert exc_info.value.message == "Options -j and --yaml are mutually exclusive."


def test_in_subcommand(runner):
    group = click.MutuallyExclusiveGroup()

    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--x", is_flag=True, mutually_exclusive=group)
    @click.option("--y", is_flag=True, mutually_exclusive=group)
    def sub(x, y):
        click.echo("sub")

    result = runner.invoke(cli, ["sub", "--x", "--y"])
    assert result.exit_code == 2
    assert "Error: Options --x and --y are mutually exclusive." in result.output
    assert runner.invoke(cli, ["sub", "--y"]).output == "sub\n"
