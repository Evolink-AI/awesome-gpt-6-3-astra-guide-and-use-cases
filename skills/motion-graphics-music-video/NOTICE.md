# NOTICE

This skill is adapted from **[makevoid/motion-graphics-music-video-skill](https://github.com/makevoid/motion-graphics-music-video-skill)** by makevoid, version 0.2.6, commit [`af16d7d3eaee36364ff057043a6b388b7b7a38fe`](https://github.com/makevoid/motion-graphics-music-video-skill/commit/af16d7d3eaee36364ff057043a6b388b7b7a38fe) (2026-12-09), released under the MIT License. The original license text, including "Copyright (c) 2026 makevoid", is kept unchanged in [LICENSE](LICENSE) and applies to this adaptation.

本 Skill 改编自 makevoid/motion-graphics-music-video-skill（v0.2.6，commit af16d7d，MIT）。原作者的研究、方案批准、分波生成与审片、p5 动效、Swift VFX、混音与合成方法保持原样；只把「把任务送给模型」这一层从 Fal 换成 EvoLink CLI，并改了相应的价格和登录说明。

Adapted on 2026-12-20. Model ids, request fields and prices were read with EvoLink CLI 0.9.0 (`evolink models schema`, `models pricing --view full`, `estimate`) on that date.

## What changed

The creative and production method is the original author's. The changes replace the provider layer only:

| Original | This adaptation |
|---|---|
| Claude Code plugin (`.claude-plugin/plugin.json`, marketplace, `FAL_AI_API_KEY` user option) | A plain skill folder installed with one `npx skills add` command; sign-in with `evolink auth login`, no key |
| `music-video` MCP server holding the Fal key | Removed; every task runs through `ruby scripts/mv.rb` because the EvoLink CLI keeps its own sign-in |
| Fal queue/storage HTTP client (Excon) | `Evolink::Client`, which calls the EvoLink CLI with `--json`: `estimate` → `generate --quote --confirm` → `tasks wait` → `download`, and `upload` for local inputs |
| Fal OpenAPI fetcher (`openapi:fetch`) | `Evolink::Schema` (`schema:fetch` / `schema:summary`) plus a bundled schema snapshot |
| Plan approval before paid Fal calls | Kept; mapped onto EvoLink's quote-then-generate flow, with an optional approved budget, quote-only runs (`DRY_RUN=1`, `quote:plan`) and a spend ledger |

Model mapping (EvoLink ids):

| Original Fal model | EvoLink model | Notes |
|---|---|---|
| GPT Image 2.6 Sunburst text-to-image / edit | `gpt-image-2.6-sunburst` | `reasoning_effort: high` → `complexity: high`; `image_size` → `size: 2752x1536`; editing adds `image_urls` |
| MiniMax H3 Max image-to-video, 1080P, `target_audio_url` | `minimax-h3-max-image-to-video` (no audio) and `minimax-h3-max-reference-to-video` (vocal as reference audio) | EvoLink's H3 Max tops out at 768p; `VIDEO_RES=2K` uses `minimax-h3-image-to-video` / `minimax-h3-reference-to-video`. The reference route does not pin the keyframe as the first frame |
| Nano Banana 2 edit (RefTorn step) | `nano-banana-2-beta` | Same model generation and 2K output; seed and output format have no field |
| Demucs (htdemucs_ft) stems | `seed-audio-1.5-audio-separation` | Prompt-driven separation, not identical to Demucs; local Demucs kept as `STEMS=local` |
| MiniMax Music 3 (optional song generation) | EvoLink AI music model (`Evolink::Models::AiMusic`) | Custom mode: style, lyrics, title, duration. The normal workflow still uses the user's own song |
| Whisper transcription | none | No EvoLink counterpart; word timings come from `audio/words.json` (lyrics, listening or a local Whisper run) |
| Stable Audio 3 SFX | none | No EvoLink counterpart; use synthesized tones or WAV files the user supplies |

## Files

Added:

- `NOTICE.md` (this file) and `LICENSE` (copied unchanged from the original repository root).
- `scripts/lib/evolink/client.rb`: EvoLink CLI client (quotes, receipts, budget check, uploads with expiry, downloads by task id, ledger).
- `scripts/lib/evolink/schema.rb` and `scripts/lib/evolink/schemas.json`: schema fetch, snapshot and validation.
- `scripts/lib/evolink/models/*.rb`: `gpt_image26.rb`, `gpt_image26_edit.rb`, `h3_max_image_to_video.rb`, `nano_banana2.rb`, `audio_separation.rb`, `music.rb`, `unsupported.rb` (Whisper and SFX stubs that explain the alternative). `base.rb` is adapted from the original `lib/fal/models/base.rb`.
- `scripts/spec/evolink_client_spec.rb`: model-id mapping, request bodies against the schemas, quote-only runs, batch quotes, budget gate, unsupported models, expired-input refresh.

Removed:

- `scripts/lib/fal/` (client, OpenAPI fetcher and model wrappers), `scripts/mcp.rb`, `scripts/lib/toolkit/mcp_server.rb`, `scripts/spec/credentials_spec.rb`. The plugin files (`.claude-plugin/`, repository `README.md`, `Rakefile`, `docs/`) were not copied.

Renamed: `scripts/lib/fal_mv_gen.rb` → `scripts/lib/mv_gen.rb` (loads the EvoLink layer instead of Fal).

Modified:

- `SKILL.md`: source section and install command; description and compatibility name EvoLink; credential, quote/approval, model-default (768p), lip-sync route and SFX notes. The rest of the text is the original.
- `references/credentials.md`: rewritten for EvoLink sign-in and the quote → generate flow (replaces the Fal key and MCP instructions).
- `references/tasks.md`: directory layout, schema tasks, EvoLink sign-in, music wrapper, paid-task list, local word timings, local Demucs option, and a new "Quotes and spending" section with 2026-12-20 EvoLink prices.
- `references/prompts.md`, `references/planning.md`, `references/production.md`, `references/testing.md`, `references/animation-audio-vfx.md`, `assets/plan-template.md`: Fal names, endpoints, resolution and pricing wording replaced with the EvoLink equivalents; no change to the creative guidance.
- `scripts/lib/pipeline/step.rb`, `items_step.rb`, `steps/*.rb`: point at the EvoLink models; default `VIDEO_RES` 768P; `items_step.rb` collects quotes in quote-only runs; `steps/music.rb` reviews locally; `steps/overlay.rb` reads `audio/words.json` instead of calling Whisper.
- `scripts/lib/toolkit/operations.rb`: EvoLink task descriptions, `schema:*`, `quote:plan`, `quote:summary`, `spend`, EvoLink or local stems, EvoLink upload, `doctor` checks the EvoLink CLI and sign-in.
- `scripts/lib/media/sfx.rb`: keeps a supplied WAV for a prompt sound; explains the missing SFX model otherwise.
- `scripts/lib/workflow/approval.rb`: optional `BUDGET_USD` recorded with the approval.
- `scripts/lib/toolkit/initializer.rb`: copies `NOTICE.md` and `LICENSE` into each project's `.skill/`.
- `scripts/lib/toolkit/test_runner.rb`, `scripts/lib/tasks.rb`, `scripts/mv.rb`: EvoLink wording; `LIVE_EVOLINK=1` for the paid test.
- `scripts/Gemfile`, `scripts/Gemfile.lock`: Excon removed, `logger` added.
- `scripts/spec/*`: Fal HTTP stubs replaced with a fake EvoLink CLI; `live_spec.rb` uses EvoLink models (opt-in, paid).

Unchanged: all p5, Python and Swift tools, media wrappers other than `sfx.rb`, workflow waves and journal, fonts, `package.json`, `requirements.txt`, and the remaining tests.
