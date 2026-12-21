# Maintenance

## Source of truth

Keep the English gallery, its detail pages and astra-usecase-curated.json in sync. The Markdown index lists every case. The routing manifest in data/content-layout.json binds each card to the same source, creator and media in all eleven languages.

## Case format

Keep the permanent case ID in the data, filenames and HTML anchors. Display the localized project title on cards, in alternative text and on detail pages. Do not print numeric case labels.

For GPT-6.3, the preview, title and detail covers open the [prompt collection](https://evolink.ai/gpt-6-3-astra-prompts?utm_source=github&utm_medium=readme&utm_campaign=gpt-6-3-astra-usecases&utm_content=maintenance_prompts). A separate [Use the API](https://evolink.ai/gpt-6-3-astra?utm_source=github&utm_medium=readme&utm_campaign=gpt-6-3-astra-usecases&utm_content=maintenance_api) link opens the model page from the gallery header, category pages and each case detail. The destination follows the clicked element even when the project used another service. Keep the original GPT-6.2 archive and reel destinations.

Keep GitHub attribution on every gallery link to EvoLink. Use `utm_source=github`, `utm_medium=readme` and `utm_campaign=gpt-6-3-astra-usecases`. Set `utm_content` by placement. For instance, `case_preview` and `case_title` distinguish the image and title on the home page, while `gallery_api`, `category_api` and `detail_api` distinguish the three API entry points. Keep the existing banner and badge tags. Put the query before any fragment. Leave original sources and media URLs intact.

Show the full creator handle and a localized Details link below the title. Keep creator profiles, original sources and full recordings accessible separately. Credit the creator, give a practical takeaway and describe the published task. Include Type and Date. Preserve any comparison conditions, secondary credits and uncertainty. Complete prompts are optional. Use the published wording when quoting one.

## Update checklist

1. Screen every source and merge reposts of the same work. Include every qualifying demonstration. Assign the next unused number to each new case and retain earlier numbers.
2. Group cards by model and task in three columns. Keep the newest model first. Update the menu counts and preserve the same order in both indexes.
   Each work has one primary category. Record a tool in the tools map in data/gallery-pages.json only when the creator identifies it. Each localized tool directory lists linked project titles, creator profiles and local detail pages. Keep negative examples, comparisons and unconfirmed guesses out of that index.
3. Put approved media on R2. Use a moving GIF for each video card and pair each clickable poster with its full video. Keep all supplementary images. Verify the hosted bytes and playback.
4. Check English first. Then update the other ten editions, including all case pages, return links and creator credits. Check desktop and narrow layouts.
5. Handle correction and removal requests. Keep credentials, working files and review evidence outside this repository.

## Validation

Run git diff --check. Compare each case with its index record and open its source, preview, return link and all full recordings. Verify the translated menus, titles, dates and attributions. Check both the public media host and GitHub rendering. At ten or more live stars, append Star History as the last README section.

With the Model Repo Pipeline and external review files available, run these checks from the repository root.

```sh
python3 "$PIPELINE_ROOT/bundled-skills/usecase-update-loop/scripts/verify_usecase_update.py" --repo . --config "$ASTRA_EVIDENCE_DIR/namespace.json" --inventory "$ASTRA_EVIDENCE_DIR/inventory.json"
python3 "$PIPELINE_ROOT/scripts/verify_localized_readmes.py" --repo . --shape usecase --run-mode recurring-update --inventory "$ASTRA_EVIDENCE_DIR/inventory.json" --usecase-schema "$ASTRA_EVIDENCE_DIR/gallery-schema.json" --usecase-schema-sha256 "$SCHEMA_SHA256"
```

## Ranked galleries

Show up to 50 previews per category in the README. Keep the three-column cards aligned at the top. Fit each preview inside 384 × 216 without cropping. Display it at 276 pixels wide. Retain the original asset in preview_original. Sort by X likes, breaking ties by ascending case number. Read the date, likes and previous_snapshot from data/gallery-pages.json. Show only the number of older counts and a link to the update log. List those projects by name in the log. Sources without X counts appear last. Preserve every case number and its individual page across all eleven editions.

Link the remaining cards from their category to its continuation. Keep empty legacy README anchors beside the category link. Each detail page links back to the matching card on the home or continuation page. Recompute these paths after every ranking change. Record additions in the update log. Place the collapsed menu after the language badges. Group categories under the two model versions and include counts and a tool link. Lead with the gallery and put Quick Start last. Keep the complete creator list in CREDITS.md. Check counts, tools, links and the 450 KiB limit on each page. Use animated previews and separate full-video links for the nine category reels in Chinese for both Chinese editions and English elsewhere.
