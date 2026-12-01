# Extras (not part of the Track 1 submission)

**The submission is `pallets/click`: [`submission/`](../submission/README.md).** The hackathon asks for one
starter repository.

During development the same factory was also run on the other two starter repositories, to show that the
pipeline does not depend on the repository or the language. Their outputs are kept here for reference only:

| Folder | Repository | What is there |
|---|---|---|
| `other-starter-repos/zod/` | colinhacks/zod (TypeScript, vitest) | 5 tasks from the Claude Code / MCP session: Harbor 5/5 (nop 0.0, oracle 1.0), 48/48 mutants caught |
| `other-starter-repos/jsoncpp/` | open-source-parsers/jsoncpp (C++, CMake/CTest) | 5 header-only feature tasks: Harbor 5/5, 72/72 mutants caught; standalone C++17 hidden tests through `factory/runner/cpp_junit_runner.py` |
| `other-starter-repos/PROVENANCE.md` | all three | authorship and manual fixes across all 15 tasks of that session |
| `provenance_fix/` | all three | the script that corrected the `model = "human"` label on 2026-11-30 (see `submission/click/PROVENANCE.md`) |

To rebuild them, use their pipeline files. Each writes to `workdir/other-repos/<repo>/` and never touches
`submission/`:

```sh
bash scripts/track1.sh jsoncpp     # configs/pipeline-jsoncpp.toml, drafts in examples/jsoncpp/drafts
bash scripts/track1.sh zod         # configs/pipeline-zod.toml; needs ~2 GB per gate container
```

- **jsoncpp terminal reproduction:** it re-validated 5/5 drafts. The gate self-test has one fixture that was
  fixed after the run, so it still needs a re-run.
- **zod terminal reproduction:** it was not finished on the 8 GB development machine.
