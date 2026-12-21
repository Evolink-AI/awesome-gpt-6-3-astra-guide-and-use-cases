# EvoLink sign-in and paid execution

This file replaces the original "Fal credentials and plugin execution" page (see [NOTICE.md](../NOTICE.md)). The original plugin kept a Fal key in Claude Code's plugin settings and exposed paid tasks through a `music-video` MCP server so the session never saw the key. With EvoLink there is no key to hide: the EvoLink CLI signs in through the browser and keeps its session in the system keyring, so the MCP server is gone and every task, paid or local, runs through `ruby scripts/mv.rb`.

## One-time setup

```sh
npm install -g @evolinkai/cli      # Node.js 22+
evolink auth login                 # opens the browser; keep the command running until it finishes
evolink auth status                # authenticated: true
```

`doctor` reports `evolink_cli` and `evolink_login`. If login is missing, ask the user to run `evolink auth login`; never ask for an API key in chat and never write one into project files. On SSH hosts the login callback port must be forwarded. `EVOLINK_CLI` can point to a different CLI binary.

## How a paid call runs

The Ruby client (`scripts/lib/evolink/client.rb`) is the only code that talks to EvoLink:

1. Checks the recorded plan approval (`config/approval.json`, written by `plan:approve`). Without it, nothing is quoted or submitted, except quote-only runs below.
2. Writes the request body to `output/quotes/` and runs `evolink estimate --model M --input-file FILE` (free). Every quote is appended to `output/quotes/quotes.jsonl`.
3. Refuses the call if the approved `BUDGET_USD` would be exceeded by what the ledger has already spent plus this quote.
4. Saves a receipt under `output/requests/` (quote id, then task id), runs `evolink generate image|video|audio --quote ID --confirm`, then `evolink tasks wait TASK_ID`.
5. Records the charge in `output/evolink/ledger.jsonl` and downloads results with `evolink download TASK_ID --output FILE --index N`.

Local inputs are sent with `evolink upload FILE` (free). Uploads are cached by file bytes until shortly before their expiry; generated result links expire after 24 hours, so a result reused as an input after 20 hours is re-uploaded from its downloaded copy.

`--confirm` conveys the approval the user gave to the plan and budget. It is not a fresh approval: present new quotes and ask again for a changed plan, a substituted model or spending beyond the budget.

## Quote-only runs

`DRY_RUN=1` in front of any `gen:*` task, and the `quote:plan` task, only run `evolink estimate`. They work before plan approval, never submit, and leave no receipt, so the agent can price the plan before asking for approval. Quotes expire after 15 minutes; production calls are quoted again at submission time.

## Recovery

An identical input reuses its saved receipt: a saved task id is waited on again rather than paid for twice. If a quote was saved but the task id was lost (the connection dropped during submission), the client runs `evolink tasks resume --quote ID` first. `NEW_REQUEST=1` deliberately creates a new paid task. Stopping a local wait does not cancel a submitted EvoLink task, which can still finish and be charged; `evolink tasks list --status processing` shows running tasks.

Only initialize and execute projects the user trusts: the toolkit intentionally loads the project's Ruby configuration and Rakefile.
