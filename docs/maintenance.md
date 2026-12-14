# Maintenance

## Source of truth

Keep the English gallery, its detail pages and astra-usecase-curated.json in sync. The Markdown index lists every case. The routing manifest in data/content-layout.json binds each card to the same source, creator and media in all eleven languages.

## Case format

Use a stable case-N anchor in the gallery and on the detail page. Link the preview and bold title to [Astra cases](https://evolink.ai/gpt-6-3-astra#astra-cases). Put the full @handle and a localized Details link on the next line. In the detail page, link the heading and covers to Astra cases, keep the creator profile and add a separate original post link and direct links to the full videos. Credit the creator, give a practical takeaway and describe the published task. Include Type and Date. Preserve any comparison conditions, secondary credits and uncertainty. Complete prompts are optional. Use the published wording when quoting one.

## Update checklist

1. Screen every source and merge reposts of the same work. Include every qualifying demonstration. Assign the next unused number to each new case and retain earlier numbers.
2. Group cards by model and task in three columns. Keep the newest model first. Update the menu counts and preserve the same order in both indexes.
   Each work has one primary category. Link to its existing case anchor from the tool index only when the creator identifies the tool used. Keep negative examples, comparisons and unconfirmed guesses out of that index.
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

Show up to 50 previews per category in the README. Keep the three-column cards aligned at the top. Fit each preview inside 384 × 216 without cropping. Display it at 276 pixels wide. Retain the original asset in preview_original. Sort by X likes, breaking ties by ascending case number. The snapshot in data/gallery-pages.json records the 14 December 2026 counts. The seven IDs under previous_snapshot use the last available count from 13 December. Sources without X counts appear last. Preserve every case number and its individual page across all eleven editions.

Link the remaining cards from their category to its continuation. Keep the case index on the README and point the detail page back to the card. Record additions in the update log. Place the collapsed menu after the language badges. Group categories under the two model versions and include counts and a tool link. Lead with the gallery and put Quick Start last. Keep the complete creator list in CREDITS.md. Check counts, tools, links and the 450 KiB limit on each page. Use animated previews and separate full-video links for the nine category reels in Chinese for both Chinese editions and English elsewhere.
