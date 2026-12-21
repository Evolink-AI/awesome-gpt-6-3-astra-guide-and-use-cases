# Ruby entry points and task recipes

## Directory layers

```text
motion-graphics-music-video/
  SKILL.md
  LICENSE + NOTICE.md            original MIT license and the list of EvoLink changes
  references/                    agent instructions
  assets/plan-template.md        planning document template
  scripts/
    mv.rb                        Ruby CLI/bootstrap/project initializer
    Rakefile                     require Ruby task registry; install delegates
    Gemfile + Gemfile.lock        Ruby dependencies, including RSpec
    package.json + lockfile      locked p5/Puppeteer dependencies
    requirements.txt             Python dependencies installed by Ruby setup
    lib/
      tasks.rb                   thin rake declarations
      toolkit/                   task application services and test runner
      workflow/                  plan approval and wave allocation
      pipeline/                  project, steps, manifests, generation/editing
      evolink/                   EvoLink CLI client, model adapters and schema snapshots
      media/                     Ruby wrappers that shell out
    tools/
      python/                    analysis, cutouts, tracking and audio mixing
      p5/                        Node renderer, JS animation library, examples; project fonts copied before rendering
      vfx/                       Swift package and Core Image effects
    spec/                        high-level RSpec contracts and E2E tests
```

`init` copies the executable toolkit to a new project with the same `Rakefile → lib → tools` layers and adds `config/`, `audio/`, `prompts/`, `docs/`, `output/`. It excludes installed dependencies, build caches, generated outputs and test scratch data. Each project is self-contained; install dependencies there with `setup`. Ruby 3.2+ is required by the OOP code. Run the CLI using the same Ruby used for Bundler.

All examples below are executed from the skill directory. Replace `/absolute/project` with the real initialized project path. `ruby scripts/mv.rb --project /absolute/project 'TASK[...]'` and, inside the project, `bundle exec rake 'TASK[...]'` are equivalent. CLI flags precede/follow the task; task arguments use Rake brackets. Quote bracket expressions in zsh. For file names containing commas, rename/copy the input in Ruby before using Rake's comma-separated arguments.

Paid recipes run through the same Ruby CLI as local ones; the EvoLink CLI supplies the sign-in (see [credentials.md](credentials.md)). Use the resolved absolute Ruby entry path from `SKILL.md`.

## Setup and inspection

```sh
ruby scripts/mv.rb --help
ruby scripts/mv.rb -T
ruby scripts/mv.rb --project /absolute/project setup
ruby scripts/mv.rb --project /absolute/project doctor
ruby scripts/mv.rb --project /absolute/project schema:fetch
ruby scripts/mv.rb --project /absolute/project schema:summary
```

`setup` calls Bundler, npm ci and Python venv/pip through Ruby. Install system Ruby, Node 22+, Chrome, FFmpeg/ffprobe and ImageMagick beforehand. On macOS install Swift/Xcode command line tools for VFX. `MV_PYTHON` overrides the local `.venv/bin/python3`; `CHROME_PATH` and `MEDIA_FONT` override detected Chrome/font paths. Install the EvoLink CLI (`npm install -g @evolinkai/cli`) and sign in once with `evolink auth login`; no key goes into prompts, config or commits. `EVOLINK_CLI` overrides the CLI path. `doctor` prints JSON booleans; `STRICT=1` makes missing dependencies fail. Tests require the full selected profile's tools and do not silently skip missing dependencies.

`fonts:list` scans installed macOS TTF/OTF files. Just before rendering, `fonts:copy[config/fonts.json]` copies a JSON mapping of project filenames to absolute source paths into the video's `tools/p5/fonts/`. Run with `--project /absolute/video-workspace`; see [Project fonts](animation-audio-vfx.md#project-fonts). Setup does not fetch fonts.

## New run configuration

When regenerating a video with approved character sheets and their original manifests, register those identities locally without uploading again:

```sh
ruby scripts/mv.rb --project /absolute/project 'ref:import[char-dev-v1,/absolute/dev.png,/absolute/original-run/manifest.json]'
```

The service verifies that the supplied image exactly matches the source manifest's local image, copies it into the new project's run and retains its existing HTTPS URL, model and request ID as provenance. Repeated identical imports are safe; a different identity must use a new versioned RUN. Both source files must exist for verification. If a hosted URL has expired, use the normal authorized upload flow and record the replacement; do not assume that an old URL still works. This imports an identity, not a finished scene. The new project can then use `import: { ref_base: "char-dev-v1" }` and generate fresh keyframes.

Invoke each import (and each differently parameterized call to the same Rake task) in a separate Ruby CLI process. Rake runs a task name once per process, even if it appears again with different bracket arguments.

`config/generations.rb` evaluates inside `Pipeline` and returns a Hash. It contains configuration, never rake bodies or shell commands:

```ruby
{
  "char-singer-v1" => { steps: [Steps::RefBase], image_model: Evolink::Models::GptImage26 },
  "s01" => {
    steps: [Steps::RefBase, Steps::Music, Steps::Keyframes, Steps::Clips, Steps::Overlay],
    import: { ref_base: "char-singer-v1" },
    **section(0, 240), plate: "background"
  },
  "s02" => {
    steps: [Steps::RefBase, Steps::Music, Steps::Keyframes, Steps::Clips, Steps::Overlay],
    import: { ref_base: "char-singer-v1" },
    **section(240, 192), plate: "s01/background"
  }
}
```

For a new identity version edited from a prior character, add a run with `steps: [Steps::RefBase], edit_from: "char-singer-v1"` and write its edit instructions in `01_ref_base.txt`. `edit_from: "s01/approved-edit"` can instead promote an existing edited keyframe. The RefBase service selects the Sunburst edit endpoint, records a new identity and leaves the source untouched. Point dependent runs at the new ID after review.

`section(at, frames)` uses full `audio/song.wav`, offset `at/24.0`, integer frame length and an empty expected-lyrics list. Set `lyrics:` to selected recognizable words if desired. Sprite scenes are the default: `Clips, Overlay` with a still keyframe `plate:`, as in the example above. The full-frame paths are exceptions that the plan must justify (see "Self-contained characters" in [prompts.md](prompts.md)): a single H3 plate uses `Video` and a 5–15 second integer duration; multi-shot plates use `Keyframes, Shots, Overlay` with no `plate:`. `track:` optionally maps names to `[x,y,size,search,from_frame]` for tracked graphics. `reference:` is an optional local reference-video path.

Set `upload_music: false` when a section only needs its local soundtrack for compositing (for example a nonsinging H3 shot with `audio: false` plus existing timed captions). `gen:music` then cuts/fits the local WAV without constructing an EvoLink client. Use `anim:prepare` for existing cues. `review:music` runs local metrics and marks transcription skipped; expected lyrics cannot be verified without a transcript. A `Video` or an audio-driven `Shots` item that reads `music.url` requires the default upload behavior. `Clips` with a separate vocal stem uploads just its actual needed stem interval.

Prompt files per run:

| File | Purpose |
|---|---|
| `01_ref_base.txt` (or `.json`) | Character prompt; JSON is sent as prompt text, not model options |
| `02_keyframes.yml` | Named image edit prompts, `base`, `refs` |
| `04_video.txt` | Single-shot H3 prompt (the Video step reads this stem) |
| `04_shots.yml` | Ordered shots, images, frames, optional audio/retime |
| `04_clips.yml` | H3/still/source sprite specifications and chroma/crop |
| `05_overlay.js` | p5 sketch, rendered through Ruby |

Read each step's `prompt` call if adding a new type. The `Evolink::Models::AiMusic` wrapper (EvoLink AI music model, custom mode: `03_music_prompt.txt` is the style, `03_music_lyrics.txt` the lyrics, empty lyrics give an instrumental) is optional for explicit song-generation requests; the normal skill uses the user's supplied song.

Example `02_keyframes.yml`:

```yaml
background:
  prompt: "Background plate matching the approved scene, visual style, lighting and colour treatment; no people or text."
singer:
  prompt: "SAME approved singer, full body, flat chroma green #00B140, limbs inside frame, no text."
reaction:
  base: singer
  prompt: "Same singer and framing; change only the expression to surprised."
duet:
  refs: [char-guest-v1]
  prompt: "Singer from image 1 and guest from image 2, separated silhouettes."
```

`base: false` omits the current ref_base; combine with `refs`. `base: other-run/keyframe` reuses an edited frame. An earlier same-run keyframe must appear before any dependent edit.

Example `04_clips.yml`:

```yaml
- name: sing
  image: singer
  seconds: 5
  audio: audio/stems/vocals.wav
  audio_at: 0
  gate: -36
  key: green
  prompt: "Same singer and approved visual style. Articulate the approved opening lyric; eyebrow raise on its joke. Locked camera, flat green, no text."
- name: surprise
  still: reaction
  key: green
```

`audio_at` is section-local, not the whole-song time. Omit `gate` if it damages consonants. `box: [x,y,w,h]`, `seed: [x,y]`, `frames`, `start`, `scale` are cutout options. Use the approved full prompt directive, style and performance details in real files; these abbreviated examples only show the schema.

## Production and review commands

```sh
NOTE='User approved the linked plan and its generation allowance' ruby scripts/mv.rb --project /absolute/project plan:approve
ruby scripts/mv.rb --project /absolute/project work:next
LOG_DIR=/absolute/evaluation/logs LIMIT=3 ruby scripts/mv.rb work:watch
JOB=singer-v1 EVIDENCE=docs/reviews/singer-v1.md ruby scripts/mv.rb --project /absolute/project work:accept
RUN=char-singer-v1 ruby scripts/mv.rb --project /absolute/project gen:ref_base
RUN=char-singer-v1 ruby scripts/mv.rb --project /absolute/project review:ref_base
RUN=s01 ruby scripts/mv.rb --project /absolute/project pipeline:all
RUN=s01 ONLY=sing FORCE=1 ruby scripts/mv.rb --project /absolute/project gen:clips
RUN=s01 RECUT=1 ONLY=sing FORCE=1 ruby scripts/mv.rb --project /absolute/project gen:clips
RUN=s01 ruby scripts/mv.rb --project /absolute/project 'anim:prepare[audio/words.json]'
RUN=s01 ruby scripts/mv.rb --project /absolute/project 'anim:preview[0,24,96,239]'
RUN=s01 ruby scripts/mv.rb --project /absolute/project anim:overlay
ruby scripts/mv.rb --project /absolute/project 'media:preview[output/clean.mp4,s01,s02]'
```

`gen:ref_base`, `gen:keyframes`, `gen:video`, `gen:shots`, H3 `gen:clips`, generated music and EvoLink stems call paid EvoLink models; each call is quoted first and submitted only after `plan:approve`. `gen:music` for an imported song is local processing plus a free EvoLink upload. `gen:overlay` reads full-song word timings from `audio/words.json` (or `WORDS=path`) because EvoLink has no transcription model; all reviews are local. `DRY_RUN=1` in front of any `gen:*` task only quotes (free) and submits nothing.

For existing reliable word timings, use `anim:prepare[full-song-words.json]` after the plate prerequisites exist, then `anim:preview`/`anim:overlay`. It accepts Whisper-style `chunks` (for example from a local Whisper run) or an array of `{w,s,e}` / `{word,start,end}`, selects this section and subtracts its song offset. With no argument it writes an empty cue list for sketches with explicitly authored timing. It also prepares configured tracks locally. `anim:overlay` records a complete manifest even on the first local render, so `review:overlay` works without `gen:overlay`.

`FORCE=1` changes cached work; `ONLY` confines ItemsStep work to named assets. A selected partial item set will not build the complete step's board until all items exist. `NEW_REQUEST=1` allows a new identical paid request; normal retries reuse saved receipts. `history[step]`, `adopt[step,request_id]`, `pick[step,index]`, `import[step,source_run]` support recovery and reuse. ItemsStep recovery uses per-item stored request IDs and reruns; adopt/pick are for single-output steps.

## Quotes and spending

EvoLink quotes are free and expire after 15 minutes; generation is billed. Before asking for approval, write one representative request per job type into `config/quote_plan.json` and quote the batch:

```json
[
  {"label": "identity sheets", "model": "gpt-image-2.6-sunburst", "count": 4,
   "input": {"prompt": "character sheet", "size": "2752x1536", "quality": "high", "complexity": "high", "output_format": "png", "n": 1},
   "pricing_parameters": {"text_input_tokens": 500, "image_output_tokens": 17000}},
  {"label": "singing clips 6 s", "model": "minimax-h3-max-reference-to-video", "count": 12,
   "input": {"prompt": "Image 1 ... Audio 1 ...", "image_urls": ["https://..."], "audio_urls": ["https://..."], "duration": 6, "quality": "768p", "aspect_ratio": "16:9"}}
]
```

```sh
ruby scripts/mv.rb --project /absolute/project 'quote:plan[config/quote_plan.json]'
DRY_RUN=1 RUN=s01 ruby scripts/mv.rb --project /absolute/project gen:keyframes
ruby scripts/mv.rb --project /absolute/project quote:summary
ruby scripts/mv.rb --project /absolute/project spend
```

Use `media:upload[path]` (free) to get URLs for representative inputs. GPT Image 2.6 Sunburst is billed on actual tokens, so its quote needs declared usage: the wrappers assume 500 text tokens and 17,000 image output tokens per 2752x1536 high-quality frame, plus 6,000 image input tokens per reference image (an assumption scaled from OpenAI's published high-quality token table, not a measured value); `spend` shows the real charges after the first wave, so re-quote with them. Seed Audio separation reserves source seconds × 6 tracks at submission and settles on the tracks actually returned.

Public reference prices read with `evolink models pricing --model M --view full` and `evolink estimate` on 2026-12-20 (account discounts not included; check [EvoLink pricing](https://evolink.ai/pricing?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=motion-graphics-music-video_pricing) before a production):

| Job | EvoLink model | Price |
|---|---|---|
| Character sheet, 2752x1536 high | `gpt-image-2.6-sunburst` | 0.027 USD per 1k image output tokens, 0.0072 per 1k image input, 0.0045 per 1k text input; about 0.46 USD per sheet and 0.50 USD per edit under the assumption above |
| H3 Max clip, 768p or 480p | `minimax-h3-max-image-to-video` / `minimax-h3-max-reference-to-video` | 0.076 USD per output second (5 s = 0.38 USD); reference audio and the first two reference images are free |
| H3 clip at 2K | `minimax-h3-image-to-video` / `minimax-h3-reference-to-video` | 0.1235 USD per output second |
| Vocal separation | `seed-audio-1.5-audio-separation` | 0.000859 USD per billed second (source seconds × tracks); a 180 s song in 2 tracks is about 0.31 USD, 0.93 USD reserved |
| Torn-paper edit (RefTorn) | `nano-banana-2-beta` | about 0.053 USD per 2K image |
| Optional AI music take | AI music model (`Evolink::Models::AiMusic`) | 0.1176 USD per request (two takes) |

A 3-minute video planned with 4 identity sheets, 30 keyframe/plate edits, 24 H3 Max clips of 6 s (144 generated seconds) and one vocal separation quotes at about 28 USD; with a 25% retry allowance on images and clips, budget about 35 USD.

## Analysis, finishing and utility tasks

```sh
ruby scripts/mv.rb --project /absolute/project 'audio:analyze[audio/source.mp3,audio]'
ruby scripts/mv.rb --project /absolute/project 'media:stems[audio/song.wav,audio/stems,vocals]'
STEMS=local ruby scripts/mv.rb --project /absolute/project 'media:stems[audio/song.wav,audio/stems,vocals]'
ruby scripts/mv.rb --project /absolute/project 'media:frames[reference.mp4,output/reference_frames,12,480]'
ruby scripts/mv.rb --project /absolute/project 'media:cuts[reference.mp4,output/cuts.json]'
ruby scripts/mv.rb --project /absolute/project 'media:mouth[output/s01/04_clips/sing,audio/stems/vocals.wav,0,120,60,40,20]'
ruby scripts/mv.rb --project /absolute/project 'anim:render[tools/p5/examples/smoke.js,tmp/smoke,48,1920,1080]'
SFX=finish-sfx ruby scripts/mv.rb --project /absolute/project sfx:gen
SFX=finish-sfx ruby scripts/mv.rb --project /absolute/project sfx:mix
VFX=finish-vfx ruby scripts/mv.rb --project /absolute/project vfx:analyze
VFX=finish-vfx ruby scripts/mv.rb --project /absolute/project 'vfx:stills[0,24,120]'
VFX=finish-vfx ruby scripts/mv.rb --project /absolute/project 'vfx:clip[96,144]'
VFX=finish-vfx ruby scripts/mv.rb --project /absolute/project vfx:render
ruby scripts/mv.rb --project /absolute/project 'media:twitter[output/finished.mp4,output/delivery-1080.mp4]'
```

`media:probe`, `media:sheet`, `media:frame`, `media:cut`, `media:cutout`, `media:sprite_box`, `media:style`, `media:concat`, `media:mux`, `media:upload` and `media:youtube` are listed by `-T` with their arguments. Export names denote encoding presets; they do not publish to platforms. For unlisted operations, add an OOP service under `lib/` and a thin registry delegate. Keep backend code under `tools/` and tests in `spec/`.

For detached lettering or debris in an RGBA sprite sequence, run `ruby scripts/mv.rb --project /absolute/project 'media:keep_component[output/raw-sprite,output/clean-sprite,320,400]'`. The seed is an integer pixel coordinate inside the intended subject in **every** input frame. The task preserves its four-connected nonzero-alpha component exactly and clears other alpha; it never expands or bridges components. Output must be a different, new or empty directory. Out-of-bounds or transparent seeds fail the whole sequence without publishing partial output. Touching text remains part of the subject and needs a separate mask; inspect the cleaned motion before use.

The packaging follows [Agent Skills script guidance](https://agentskills.io/skill-creation/using-scripts): relative entry paths, explicit prerequisites, noninteractive arguments, help, meaningful failure codes and compact results. Ruby OOP methods own execution and delegate backend work.
