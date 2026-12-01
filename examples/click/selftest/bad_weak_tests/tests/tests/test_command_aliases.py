import click


def test_aliases_default_is_empty_list():
    assert click.Command("x").aliases == []
