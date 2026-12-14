# Maintenance

## Source of truth

Keep the English gallery, its detail pages and astra-usecase-curated.json in sync. The Markdown index lists every case. The routing manifest in data/content-layout.json binds each card to the same source, creator and media in all eleven languages.

## Case format

Use a stable case-N anchor in the gallery and on the detail page. Link the preview to that page and the title to the public source. Credit the creator, give a practical takeaway and describe the published task. Include Type and Date. Preserve any comparison conditions, secondary credits and uncertainty. Complete prompts are optional. Use the published wording when quoting one.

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

## Language editions

Measure the complete compact README for each language separately. Keep editions under 450 KiB on one page. For larger editions, list the category pages in data/gallery-pages.json and retain all case anchors on the homepage. Check each menu count, recent addition, tool link and return path. Verify that each case appears in exactly one gallery in its language.
