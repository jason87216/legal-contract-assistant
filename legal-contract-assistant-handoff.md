# Legal Contract Assistant Handoff

## Next Session Focus

The user invoked `$handoff` after starting `$to-prd`. The next session will likely continue product/PRD planning or implementation planning for the Taiwan contract review agent, especially around workflow/node representation, reusable statute retrieval tools, MCP/native tool calling, and release packaging.

## Project Location

Use the moved project path:

`D:\ai_class\projects\legal-contract-assistant`

The older path in some environment context, `D:\ai_class\ai_helper\legal-contract-assistant`, is stale and may not exist. Use explicit `workdir` pointing to the new path.

## Current Product State

This project is a local Taiwan contract review agent with:

- FastAPI backend serving a React GUI.
- CLI and GUI review flows.
- SQLite statute cache seeded for sale, labor, and lease contract contexts.
- Reusable statute retrieval/tool layer.
- MCP server exposing statute tools.
- Native LLM tool-calling support for provider implementations.
- Dry-run/noop report generation when no API key is configured.
- API key storage in local `.env`, masked in GUI.
- Windows release packaging via PowerShell.

Do not duplicate detailed architecture already documented in:

- `D:\ai_class\projects\legal-contract-assistant\README.md`
- `D:\ai_class\projects\legal-contract-assistant\docs\overview.md`
- `D:\ai_class\projects\legal-contract-assistant\USER_GUIDE.zh-TW.md`
- `D:\ai_class\projects\legal-contract-assistant\START_HERE.zh-TW.md`
- `D:\ai_class\projects\legal-contract-assistant\RELEASE_NOTES.md`

## Important Recent Decisions

- User wants a packaged local GUI agent, not only CLI.
- User wants the contract mode still selectable by the user; removed emphasis on automatic contract-type classification.
- Statute retrieval should be reusable as tools, not only an internal query function.
- Vector retrieval was discussed and explicitly postponed; do not add it unless user reopens it.
- Current desired retrieval flow: extract contract keywords, retrieve candidate cached statutes, then allow LLM tool calling to confirm, search more, or cite exact articles.
- If cached statutes do not contain a corresponding statute, provider prompt/logic should require tool query instead of claiming no law exists.
- GUI should not display tool trace by default.
- Report should include contract simple introduction and more concrete modification suggestions.
- GUI now supports review perspective: neutral, party_a, party_b.
- Party A output should include directly editable clause examples.
- Party B output should include rights-preservation, negotiation points, evidence preservation, and refusal points.

## Git State At Handoff

Latest commits:

- `d27fa91 Build packaged contract review agent workflow`
- `9b58866 Ignore local trash and Chinese guide duplicate`
- `3875e73 Build packaged GUI contract review agent`

GitHub push was completed earlier for `d27fa91` to `origin/main`.

Current working tree at handoff had uncommitted changes:

- `M README.md`
- `M RELEASE_NOTES.md`
- `M docs/overview.md`
- `D gpt__propose.txt`

Do not blindly commit these. Inspect diffs first. `gpt__propose.txt` deletion has repeatedly remained unstaged/untouched to avoid losing reference material.

## Build And Tooling State

Node/npm was repaired and relocated under tools using MSI/winget rather than manual file moves.

Current Node/npm location:

- `D:\ai_class\tools\nodejs\node.exe`
- `D:\ai_class\tools\nodejs\npm.cmd`

Verified versions:

- Node `v26.4.0`
- npm `11.17.0`

Machine PATH includes `D:\ai_class\tools\nodejs\`, but already-open shells may need restart. If current shell cannot find `node`, use full path or temporarily prepend PATH:

```powershell
$env:Path = 'D:\ai_class\tools\nodejs;' + $env:Path
```

Frontend build was verified after relocation using the tools Node/npm.

Latest release zip generated:

`D:\ai_class\projects\legal-contract-assistant\dist\legal-contract-assistant-gui-20260627-115926.zip`

Do not rebuild/repackage after every small edit; user explicitly prefers building a zip when preparing release/git, not on every modification.

## Tests Known From Recent Session

Before path move and subsequent work, backend pytest passed:

- `43 passed, 1 warning`

After Node/npm relocation, frontend build passed with Vite.

If validating again, prefer:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp .pytest-basetemp-git
$env:Path = 'D:\ai_class\tools\nodejs;' + $env:Path
npm run build
```

Use elevated execution if moved-path ACLs cause write failures. Do not delete caches without explicit user approval.

## PRD Skill Context

The user invoked `$to-prd` immediately before `$handoff`. The PRD skill was read from:

`D:\ai_class\.agents\skills\matt-engineering--to-prd\SKILL.md`

The proposed test seams were:

1. Highest seam: `POST /api/review` as the main user workflow boundary.
2. Tool seam: `statute_tools` for `search_statutes`, `retrieve_candidate_articles`, and `lookup_article`.
3. Provider seam: LLM provider tool-calling behavior, especially forced statute lookup when cache candidates are insufficient.

Recommended PRD testing strategy: primarily use `POST /api/review` as the highest seam, with the other two as supporting lower-level tests.

The to-prd skill expects publishing to an issue tracker and applying `ready-for-agent`, but no issue tracker tool or triage setup was available in the session. If continuing PRD work, either produce a PRD draft locally or ask the user to provide the issue tracker mechanism.

## Suggested Skills

- `$to-prd`: Use if the next task is to synthesize a PRD from the current project and conversation.
- `$handoff`: Use again before ending another long session.
- `teach`: Useful because the user wants mentoring explanations for Git, API key safety, Codex usage, and project workflow.
- `browser:control-in-app-browser`: Useful for verifying the local GUI at `http://127.0.0.1:8787` if the app is running.

## User Preferences And Safety Rules

- Prefer Chinese responses.
- Explain goal and approach before edits.
- Before code changes, state which files will be modified.
- User is learning; explain commands when they may be unfamiliar.
- Do not write to `D:\ai_class\learning\learning.db` unless the user explicitly confirms the proposed learning note.
- Never expose full API keys or secrets.
- Do not commit `.env`, auth files, private keys, local caches, dependency folders, installers, or local tool state.
- Avoid destructive commands: no `rm`, `del`, `Remove-Item`, `git clean`, `git reset --hard` unless explicit high-risk workflow approval is given.
- For file deletion, explain, list exact affected paths, prefer moving to `_trash`/`_archive`, and wait for explicit confirmation.
- Do not use `git add .` by default; stage specific files.
- Before commit, run status, staged diff, and secret checks.
- Do not push unless explicitly asked.

## Sensitive Data Handling

No API keys or secrets are included in this handoff. The project stores user API keys in local `.env`; never print or commit it.
