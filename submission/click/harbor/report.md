# Task Factory run ae8a6d181757

- Repository: click at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (https://github.com/pallets/click)
- Snapshot: `click-cf19179` (live); policy: {"auto_approve": true, "target": 5, "overgenerate": 2.5, "harbor": "required"}
- Status: running, None s

## Yield

- Valid tasks / proposals: 0/14 (0%); distinct valid tasks: 0
- Proposal states: DRAFTED 13, REJECTED 1
- Peer references looked at: 6; ideas the critic found already implemented: 1
- Critic pass rate: 0/1 (0%); deterministic check rejections: 0

## Peer repos

| Peer | Status | Licence | Lang | Overlap | Design | Maturity | Ecosystem | Total | Gap |
|---|---|---|---|---|---|---|---|---|---|
| fastapi/typer | selected | MIT | Python | 0.205 | 0.264 | 0.983 | 0.911 | **0.365** | 22 |
| simonw/click-app | selected | Apache-2.0 | Python | 0.029 | 0.241 | 0.833 | 0.9 | **0.239** | 28 |
| Textualize/textual | selected | MIT | Python | 0.0 | 0.224 | 1.0 | 0.938 | **0.239** | 40 |
| google/python-fire | cut | NOASSERTION | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| ewels/rich-click | cut | MIT | Python | 0.0 | 0.0 | 0.859 | 0.0 | **0.0** | 0 |
| tqdm/shtab | cut | NOASSERTION | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| tiangolo/typer-cli | cut | MIT | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| pallets/flask | cut | BSD-3-Clause | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| tqdm/tqdm | cut | NOASSERTION | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| pallets/pallets-sphinx-themes | cut | BSD-3-Clause | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| httpie/cli | cut | BSD-3-Clause | Python | 0.0 | 0.0 | 0.82 | 0.0 | **0.0** | 0 |
| simonw/sqlite-utils | cut | Apache-2.0 | Python | 0.0 | 0.0 | 0.898 | 0.0 | **0.0** | 0 |
| pallets/werkzeug | cut | BSD-3-Clause | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| sloria/doitlive | cut | MIT | Python | 0.0 | 0.0 | 0.916 | 0.0 | **0.0** | 0 |
| simonw/csvs-to-sqlite | cut | Apache-2.0 | Python | 0.0 | 0.0 | 0.864 | 0.0 | **0.0** | 0 |
| Kohei-Wada/taskdog | cut | MIT | Python | 0.0 | 0.0 | 0.828 | 0.0 | **0.0** | 0 |
| simonw/csv-diff | cut | Apache-2.0 | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| yt-dlp/yt-dlp | cut | Unlicense | Python | 0.0 | 0.0 | 1.0 | 0.0 | **0.0** | 0 |
| Aider-AI/aider | cut | Apache-2.0 | Python | 0.0 | 0.0 | 0.91 | 0.0 | **0.0** | 0 |
| pallets/jinja | cut | BSD-3-Clause | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| NotJoeMartinez/yt-fts | cut | Unlicense | Python | 0.0 | 0.0 | 0.8 | 0.0 | **0.0** | 0 |
| sherlock-project/sherlock | cut | MIT | Python | 0.0 | 0.0 | 1.0 | 0.0 | **0.0** | 0 |
| Panniantong/Agent-Reach | cut | MIT | Python | 0.0 | 0.0 | 1.0 | 0.0 | **0.0** | 0 |
| Raogurucharan/Click-Python-Package | cut | None | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |
| RenatoSouzaAN/flask-project | cut | None | Python | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | 0 |

## Novelty rejections

- Argument help text in help output (https://github.com/pallets/click/issues/587): works today: @click.command()
@click.argument('filename', help='Input file to process')
def cli(filename):
    pass

cli(['--help']); example ran in the sandbox: Usage: factory_example.py [OPTIONS] FILENAME

Positional arguments:
  FILENAME  Input file to process

Options:
  --help  Show this message and exit.; src/click/core.py:3705-3708: Argument class docstring documents 'help' parameter added in 8.5.0; src/click/core.py:3717: Argument.__init__ accepts help parameter; src/click/core.py:1308-1319: format_arguments creates 'Positional arguments:' section when any argument has help; src/click/core.py:3782-3793: Argument.get_help_record returns (metavar, help or ''); tests/test_arguments.py:295-311: test_argument_help verifies the feature works end-to-end

## Manual edits

- none

## Declarations (every model, agent and tool used)

- git: git version 2.53.0
- docker: Docker version 29.1.3, build 29.1.3-0ubuntu4.1
