import pytest

import click


class Counter:
    def __init__(self, start=0):
        self.calls = 0
        self.start = start

    def __call__(self, *args):
        assert args == ()
        self.calls += 1
        return self.start + self.calls


def test_attribute():
    f = Counter()
    assert click.Option(["--n"], default_factory=f).default_factory is f
    assert click.Argument(["n"], default_factory=f).default_factory is f
    assert click.Option(["--m"]).default_factory is None
    assert f.calls == 0


@pytest.mark.parametrize("bad", [1, "abc", [1]])
def test_not_callable(bad):
    assert click.Option(["--ok"], default_factory=list).default_factory is list
    with pytest.raises(TypeError):
        click.Option(["--n"], default_factory=bad)


@pytest.mark.parametrize("default", [1, None, ""])
def test_default_and_factory_exclusive(default):
    assert click.Option(["--ok"], default_factory=list).default_factory is list
    with pytest.raises(TypeError):
        click.Option(["--n"], default=default, default_factory=list)
    with pytest.raises(TypeError):
        click.Argument(["n"], default=default, default_factory=list)


def test_default_with_none_factory_ok():
    opt = click.Option(["--n"], default=3, default_factory=None)
    assert opt.default == 3
    assert opt.default_factory is None
    assert click.Option(["--ok"], default_factory=list).default_factory is list


def test_called_per_invocation(runner):
    f = Counter(start=10)

    @click.command()
    @click.option("--n", type=int, default_factory=f)
    def cli(n):
        click.echo(repr(n))

    assert f.calls == 0
    assert runner.invoke(cli, []).output == "11\n"
    assert runner.invoke(cli, []).output == "12\n"
    assert f.calls == 2


def test_not_called_when_value_given(runner):
    f = Counter()

    @click.command()
    @click.option("--n", type=int, default_factory=f, envvar="DF_N")
    def cli(n):
        click.echo(repr(n))

    assert runner.invoke(cli, ["--n", "7"]).output == "7\n"
    assert runner.invoke(cli, [], env={"DF_N": "8"}).output == "8\n"
    assert runner.invoke(cli, [], default_map={"n": 9}).output == "9\n"
    assert f.calls == 0


def test_callable_result_not_called(runner):
    class Thing:
        pass

    @click.command()
    @click.option("--cls", type=click.UNPROCESSED, default_factory=lambda: Thing)
    def cli(cls):
        click.echo(cls is Thing)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "True\n"


def test_get_default_call_flag():
    def factory():
        return [1, 2]

    opt = click.Option(["--x"], default_factory=factory)
    ctx = click.Context(click.Command("c", params=[opt]))
    assert opt.get_default(ctx, call=False) is factory
    assert opt.get_default(ctx) == [1, 2]

    arg = click.Argument(["y"], default_factory=factory)
    assert arg.get_default(ctx, call=False) is factory
    assert arg.get_default(ctx) == [1, 2]
    assert click.Parameter.get_default(arg, ctx) == [1, 2]


def test_get_default_calls_factory_once():
    f = Counter()
    opt = click.Option(["--x"], default_factory=f)
    ctx = click.Context(click.Command("c", params=[opt]))
    assert opt.get_default(ctx) == 1
    assert f.calls == 1


def test_get_default_respects_default_map():
    f = Counter()
    opt = click.Option(["--x"], default_factory=f)
    ctx = click.Context(click.Command("c", params=[opt]), default_map={"x": "dm"})
    assert opt.get_default(ctx) == "dm"
    assert f.calls == 0


def test_type_conversion_and_callback(runner):
    @click.command()
    @click.option(
        "--n",
        type=int,
        default_factory=lambda: "41",
        callback=lambda ctx, p, v: v + 1,
    )
    @click.pass_context
    def cli(ctx, n):
        click.echo(f"{n!r} {ctx.get_parameter_source('n').name}")

    result = runner.invoke(cli, [])
    assert result.output == "42 DEFAULT\n"


def test_multiple_option(runner):
    @click.command()
    @click.option("--tag", multiple=True, default_factory=lambda: ["a", "b"])
    def cli(tag):
        click.echo(repr(tag))

    assert runner.invoke(cli, []).output == "('a', 'b')\n"
    assert runner.invoke(cli, ["--tag", "z"]).output == "('z',)\n"


def test_factory_sees_current_context(runner):
    def factory():
        return click.get_current_context().info_name

    @click.command()
    @click.option("--who", default_factory=factory)
    def cli(who):
        click.echo(who)

    assert runner.invoke(cli, [], prog_name="tool").output == "tool\n"


def test_argument_not_required(runner):
    @click.command()
    @click.argument("name", default_factory=lambda: "anon")
    def cli(name):
        click.echo(name)

    param = cli.params[0]
    assert param.required is False
    assert click.Argument(["plain"]).required is True
    assert click.Argument(["plain"], default_factory=None).required is True
    assert click.Argument(["many"], nargs=-1, default_factory=tuple).required is False
    assert runner.invoke(cli, []).output == "anon\n"
    assert runner.invoke(cli, ["bob"]).output == "bob\n"
    help_result = runner.invoke(cli, ["--help"])
    assert "[NAME]" in help_result.output


def test_argument_explicit_required(runner):
    @click.command()
    @click.argument("name", required=True, default_factory=lambda: "anon")
    def cli(name):
        click.echo(name)

    assert cli.params[0].required is True


def test_help_shows_dynamic_without_calling(runner):
    f = Counter()

    @click.command()
    @click.option("--n", default_factory=f, show_default=True)
    @click.option("--m", default_factory=f, show_default="computed")
    @click.option("--k", default_factory=f)
    def cli(n, m, k):
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    lines = result.output.splitlines()
    n_line = next(line for line in lines if "--n" in line)
    m_line = next(line for line in lines if "--m" in line)
    k_line = next(line for line in lines if "--k" in line)
    assert "[default: (dynamic)]" in n_line
    assert "[default: (computed)]" in m_line
    assert "default" not in k_line
    assert f.calls == 0


def test_help_default_map_overrides_factory(runner):
    f = Counter()

    @click.command()
    @click.option("--n", default_factory=f, show_default=True)
    @click.option("--m", default=5, show_default=True)
    def cli(n, m):
        pass

    result = runner.invoke(cli, ["--help"], default_map={"n": "from-map"})
    lines = result.output.splitlines()
    n_line = next(line for line in lines if "--n" in line)
    m_line = next(line for line in lines if "--m" in line)
    assert "[default: from-map]" in n_line
    assert "dynamic" not in result.output
    assert "[default: 5]" in m_line
    assert f.calls == 0


def test_help_context_show_default(runner):
    @click.command(context_settings={"show_default": True})
    @click.option("--n", default_factory=type)
    def cli(n):
        pass

    result = runner.invoke(cli, ["--help"])
    assert "[default: (dynamic)]" in result.output


def test_prompt_uses_factory_default(runner):
    @click.command()
    @click.option("--name", prompt=True, default_factory=lambda: "guest")
    def cli(name):
        click.echo(f"hello {name}")

    result = runner.invoke(cli, [], input="\n")
    assert result.exit_code == 0, result.output
    assert "Name [guest]:" in result.output
    assert result.output.endswith("hello guest\n")


def test_info_dict_default_none():
    opt = click.Option(["--n"], default_factory=lambda: 5)
    info = opt.to_info_dict()
    assert info["default"] is None
    assert "default_factory" not in info
    assert opt.default_factory() == 5


@pytest.mark.parametrize(
    "args, expected", [([], "'a'"), (["--b"], "'b'"), (["--a"], "'a'")]
)
def test_factory_default_wins_feature_switch(runner, args, expected):
    @click.command()
    @click.option("--a", "fmt", flag_value="a", default_factory=lambda: "a")
    @click.option("--b", "fmt", flag_value="b")
    def cli(fmt):
        click.echo(repr(fmt))

    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert result.output == f"{expected}\n"


def test_factory_default_wins_feature_switch_reversed(runner):
    @click.command()
    @click.option("--b", "fmt", flag_value="b")
    @click.option("--a", "fmt", flag_value="a", default_factory=lambda: "a")
    def cli(fmt):
        click.echo(repr(fmt))

    assert runner.invoke(cli, []).output == "'a'\n"
