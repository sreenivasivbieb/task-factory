import click


def _cli():
    @click.group()
    def cli():
        pass

    @cli.command()
    def remove():
        click.echo("remove")

    return cli


def test_registered_name_still_works(runner):
    assert runner.invoke(_cli(), ["remove"]).output == "remove\n"


def test_unknown_name_still_fails(runner):
    result = runner.invoke(_cli(), ["rmx"])
    assert result.exit_code == 2
    assert "No such command 'rmx'" in result.output
