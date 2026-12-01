import pytest

import click


def _sections(output):
    """Map each section heading to the first token of its rows, in order."""
    sections = []
    current = None
    for line in output.splitlines():
        if line and not line.startswith(" ") and line.endswith(":"):
            current = (line[:-1], [])
            sections.append(current)
        elif current is not None and line.startswith("  ") and line.strip():
            current[1].append(line.split()[0].rstrip(","))
    return sections


def test_attribute_and_strip():
    assert click.Option(["--a"]).help_group is None
    assert click.Option(["--a"], help_group="Network").help_group == "Network"
    assert click.Option(["--a"], help_group="  Network  ").help_group == "Network"


@pytest.mark.parametrize("bad", [1, ["Network"], b"Network"])
def test_wrong_type(bad):
    assert click.Option(["--ok"], help_group="X").help_group == "X"
    with pytest.raises(TypeError):
        click.Option(["--a"], help_group=bad)


@pytest.mark.parametrize("bad", ["", "   ", "\t\n"])
def test_empty_rejected(bad):
    assert click.Option(["--ok"], help_group="X").help_group == "X"
    with pytest.raises(ValueError):
        click.Option(["--a"], help_group=bad)


def test_argument_rejects_keyword():
    assert click.Option(["--ok"], help_group="X").help_group == "X"
    with pytest.raises(TypeError):
        click.Argument(["x"], help_group="X")


def test_sections_order(runner):
    @click.command()
    @click.option("--host", help_group="Connection options", help="Host.")
    @click.option("--verbose", is_flag=True, help="Chatty.")
    @click.option("--format", help_group="Output options", help="Fmt.")
    @click.option("--port", help_group="Connection options", help="Port.")
    @click.option("--color", is_flag=True, help_group="Output options")
    def cli(host, verbose, format, port, color):
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert _sections(result.output) == [
        ("Options", ["--verbose", "--help"]),
        ("Connection options", ["--host", "--port"]),
        ("Output options", ["--format", "--color"]),
    ]
    assert "  --host TEXT" in result.output
    assert "Host." in result.output


def test_only_grouped_options(runner):
    @click.command(add_help_option=False)
    @click.option("--b", help_group="Beta")
    @click.option("--a", help_group="Alpha")
    def cli(a, b):
        pass

    result = runner.invoke(cli, [])
    help_text = cli.get_help(click.Context(cli, info_name="cli"))
    assert _sections(help_text) == [("Beta", ["--b"]), ("Alpha", ["--a"])]
    assert "Options:" not in help_text
    assert result.exit_code == 0


def test_case_sensitive_groups():
    @click.command()
    @click.option("--a", help_group="Network")
    @click.option("--b", help_group="network")
    @click.option("--c", help_group=" Network")
    def cli(a, b, c):
        pass

    help_text = cli.get_help(click.Context(cli, info_name="cli"))
    assert _sections(help_text) == [
        ("Options", ["--help"]),
        ("Network", ["--a", "--c"]),
        ("network", ["--b"]),
    ]


def test_hidden_options(runner):
    @click.command()
    @click.option("--secret", hidden=True, help_group="Internal")
    @click.option("--debug", hidden=True, help_group="Debug")
    @click.option("--trace", help_group="Debug")
    def cli(secret, debug, trace):
        click.echo(f"{secret} {debug} {trace}")

    result = runner.invoke(cli, ["--help"])
    assert _sections(result.output) == [
        ("Options", ["--help"]),
        ("Debug", ["--trace"]),
    ]
    assert "Internal" not in result.output
    assert "--secret" not in result.output
    ok = runner.invoke(cli, ["--secret", "s", "--debug", "d", "--trace", "t"])
    assert ok.output == "s d t\n"


def test_group_commands_after_option_sections(runner):
    @click.group()
    @click.option("--profile", help_group="Auth")
    def cli(profile):
        pass

    @cli.command()
    def sync():
        """Sync."""

    result = runner.invoke(cli, ["--help"])
    assert _sections(result.output) == [
        ("Options", ["--help"]),
        ("Auth", ["--profile"]),
        ("Commands", ["sync"]),
    ]


def test_parsing_unaffected(runner):
    @click.command()
    @click.option("--n", type=int, default=1, help_group="Numbers")
    @click.option("--flag/--no-flag", default=True, help_group="Flags")
    def cli(n, flag):
        click.echo(f"{n} {flag}")

    assert runner.invoke(cli, ["--n", "5", "--no-flag"]).output == "5 False\n"
    assert runner.invoke(cli, []).output == "1 True\n"


def test_unchanged_without_groups(runner):
    @click.command()
    @click.option("--a", help="A.")
    @click.option("--b", is_flag=True, help="B.")
    def cli(a, b):
        pass

    result = runner.invoke(cli, ["--help"])
    assert _sections(result.output) == [("Options", ["--a", "--b", "--help"])]
    assert all(isinstance(p, click.Option) and p.help_group is None for p in cli.params)


def test_show_default_and_required_in_group(runner):
    @click.command()
    @click.option("--n", default=3, show_default=True, help_group="Tuning")
    @click.option("--key", required=True, help_group="Tuning")
    def cli(n, key):
        pass

    result = runner.invoke(cli, ["--help"])
    tuning = result.output.split("Tuning:", 1)[1]
    assert "[default: 3]" in tuning
    assert "[required]" in tuning
    assert "Options:" in result.output.split("Tuning:", 1)[0]
