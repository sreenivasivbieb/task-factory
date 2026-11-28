import pytest

import click


def add(n):
    def cb(ctx, param, value):
        return value + n

    return cb


def mul(n):
    def cb(ctx, param, value):
        return value * n

    return cb


def record(log, tag):
    def cb(ctx, param, value):
        log.append((tag, value))
        return value

    return cb


def test_callbacks_attribute_variants():
    f = add(1)
    g = mul(2)

    p = click.Option(["--a"])
    assert p.callbacks == ()
    assert p.callback is None

    p = click.Option(["--a"], callback=f)
    assert p.callbacks == (f,)
    assert p.callback is f

    p = click.Option(["--a"], callback=[f])
    assert p.callbacks == (f,)
    assert p.callback is f

    p = click.Option(["--a"], callback=[])
    assert p.callbacks == ()
    assert p.callback is None

    p = click.Argument(["a"], callback=(f, g))
    assert p.callbacks == (f, g)
    assert isinstance(p.callbacks, tuple)
    assert callable(p.callback)
    assert p.callback is not f and p.callback is not g


def test_sequence_copied():
    f = add(1)
    items = [f, mul(2)]
    p = click.Option(["--a"], callback=items)
    items.append(add(100))
    items[0] = mul(0)
    assert len(p.callbacks) == 2
    assert p.callbacks[0] is f


@pytest.mark.parametrize("bad", ["upper", 5, object()])
def test_non_callable_callback(bad):
    assert click.Option(["--ok"], callback=[add(1)]).callbacks
    with pytest.raises(TypeError):
        click.Option(["--a"], callback=bad)


@pytest.mark.parametrize("bad", [[add(1), "x"], (None,), [add(1), 3, mul(2)]])
def test_non_callable_item(bad):
    assert click.Option(["--ok"], callback=[add(1)]).callbacks
    with pytest.raises(TypeError):
        click.Option(["--a"], callback=bad)


@pytest.mark.parametrize(
    "callbacks, expected",
    [
        ([add(1), mul(10)], 30),
        ([mul(10), add(1)], 21),
        ((add(1), add(2), mul(3)), 15),
        ([add(5)], 7),
        ([], 2),
    ],
)
def test_pipeline_order(runner, callbacks, expected):
    @click.command()
    @click.option("--n", type=int, callback=callbacks)
    def cli(n):
        click.echo(repr(n))

    result = runner.invoke(cli, ["--n", "2"])
    assert result.exit_code == 0, result.output
    assert result.output == f"{expected}\n"


def test_each_receives_previous_and_ctx_param(runner):
    log = []
    seen = []

    def check(ctx, param, value):
        seen.append((ctx.info_name, param.name, ctx.params.get("first")))
        return value

    @click.command()
    @click.option("--first", default="F")
    @click.option(
        "--path",
        callback=[record(log, "a"), lambda c, p, v: v.upper(), record(log, "b"), check],
    )
    def cli(first, path):
        click.echo(path)

    result = runner.invoke(cli, ["--first", "F", "--path", "abc"], prog_name="tool")
    assert result.output == "ABC\n"
    assert log == [("a", "abc"), ("b", "ABC")]
    assert seen == [("tool", "path", "F")]


def test_error_stops_pipeline(runner):
    log = []

    def fail(ctx, param, value):
        raise click.BadParameter("nope")

    @click.command()
    @click.option("--n", type=int, callback=[record(log, "a"), fail, record(log, "c")])
    def cli(n):
        click.echo("ran")

    result = runner.invoke(cli, ["--n", "1"])
    assert result.exit_code == 2
    assert "Invalid value for '--n': nope" in result.output
    assert "ran" not in result.output
    assert log == [("a", 1)]


def test_default_and_envvar_sources(runner):
    @click.command()
    @click.option("--n", type=int, default=4, envvar="PIPE_N", callback=[add(1), mul(2)])
    def cli(n):
        click.echo(repr(n))

    assert runner.invoke(cli, []).output == "10\n"
    assert runner.invoke(cli, [], env={"PIPE_N": "0"}).output == "2\n"
    assert runner.invoke(cli, [], default_map={"n": 1}).output == "4\n"


def test_missing_value_first_gets_none(runner):
    log = []

    @click.command()
    @click.option("--name", callback=[record(log, "a"), lambda c, p, v: v or "anon"])
    def cli(name):
        click.echo(name)

    assert runner.invoke(cli, []).output == "anon\n"
    assert log == [("a", None)]


def test_bool_flag_not_given(runner):
    log = []

    @click.command()
    @click.option("--flag", is_flag=True, callback=[record(log, "a"), lambda c, p, v: not v])
    def cli(flag):
        click.echo(repr(flag))

    assert runner.invoke(cli, []).output == "True\n"
    assert runner.invoke(cli, ["--flag"]).output == "False\n"
    assert log == [("a", False), ("a", True)]


def test_argument_pipeline(runner):
    @click.command()
    @click.argument("words", nargs=-1, callback=[lambda c, p, v: v[::-1], lambda c, p, v: "-".join(v)])
    def cli(words):
        click.echo(words)

    assert runner.invoke(cli, ["a", "b", "c"]).output == "c-b-a\n"


def test_single_callback_unchanged(runner):
    def cb(ctx, param, value):
        return value * 2

    @click.command()
    @click.option("--n", type=int, callback=cb)
    def cli(n):
        click.echo(repr(n))

    assert cli.params[0].callback is cb
    assert cli.params[0].callbacks == (cb,)
    assert runner.invoke(cli, ["--n", "21"]).output == "42\n"


def test_pipeline_callable_directly():
    f, g = add(1), mul(5)
    opt = click.Option(["--n"], callback=[f, g])
    ctx = click.Context(click.Command("c", params=[opt]))
    assert opt.callback(ctx, opt, 1) == 10
    assert opt.callback(ctx, opt, 0) == 5
