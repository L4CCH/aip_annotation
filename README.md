# Labeling scientific contributions in oral history interviews

## What we are trying to learn

We want to find descriptions of people's work in science. This can include developing ideas, building equipment, organizing research, handling administrative work, and providing support or care that helps scientific work happen.

For each contribution, record:

1. **Who did the work?** A named person, an unnamed person, or a group can all count.
2. **What did they do?** Write a short description supported by the interview.
3. **What words support your decision?** Copy the exact quotation and record where it appears in the transcript.

You are labeling what the interview says. You are not being asked to verify that the historical event really happened. The software prepares passages and checks your files; it does not decide which contributions exist.

The categories in this guide are starting suggestions. During a small practice round, the team must agree on what counts, how to handle difficult cases, and how to distinguish overlapping categories. The project lead should finalize these rules before the main labeling round. This workflow follows the supplied project plan, updated October 2, 2026.

## Start here if you are an annotator

### Get the prepared data for your task

Ask the project lead for access to the files you need from the [Google Drive data folder](https://drive.google.com/drive/folders/1WnfJqldPjp07kOwekQSh9HBSeB--fcDQ?usp=drive_link). Keep the filenames unchanged and place prepared files under `annotation_data/`. Use files from the same preparation run as your assigned CSVs.

| File | Required for |
|---|---|
| `interviews.jsonl` | Quotation localization and CSV import validation. |
| `development_passages.jsonl`, `test_passages.jsonl` | Quotation localization, CSV import/export, and the benchmark statistics script. The importer expects both splits. |
| `development_claims.jsonl`, `test_claims.jsonl`, `development_spans.jsonl`, `test_spans.jsonl` | CSV export. Obtain the appropriate template or authorized annotations from the project lead. |
| `passages.jsonl` | Computing full-population passage length medians and inspecting the full passage inventory. This file contains lexical candidate flags, so access is for the project lead or authorized researchers outside blind annotation. |
| `manifest.json` | Reproducing aggregate sampling and benchmark statistics. Obtain it from the project lead. Keep the full manifest private during blind annotation. |
| Original AIP JSON export | Regenerating benchmark data. Ask the project lead for authorized access and place the export at `data/raw_data/all_json_2024Sep24.json` or pass its path with `--input`. |

Access to AIP archival material is governed by the archive's terms and permissions. Software licensing does not grant redistribution rights for that material.

### Create your own annotation master sheet

1. Open the [annotation master sheet template](https://docs.google.com/spreadsheets/d/1qMM3ypMU1rK-S3q6n8gTv8PYcDFGNfIlay6WtaonwJI/edit?usp=sharing).
2. Select **File → Make a copy** to create your own Google Sheet.
3. Rename your copy with your UW NetID, for example, `Annotation Master Sheet - yournetid`.
4. Place your master sheet copy in the [annotation master sheets folder](https://drive.google.com/drive/folders/1W35MX4Vxr8PUX2z40HeK3i739BZc5z2n?usp=drive_link).
5. Use your copy to track your annotation assignments and progress. Keep the original template unchanged and continue recording passage decisions, claims, and spans in your own annotation CSV files as described below.

### Begin annotating

1. Read this guide and complete the team's practice batch of development passages.
2. Find your assigned passages in [ANNOTATION_ASSIGNMENTS.csv](ANNOTATION_ASSIGNMENTS.csv), which lists two annotators for every development and test passage. Work in your own copy of the six CSV files. Keep the generated originals unchanged.
3. Read a passage and its surrounding conversation.
4. Record your passage decision, each contribution claim, and the exact supporting text in the three linked spreadsheets.
5. Flag difficult cases and record why you are unsure.
6. Have your files checked with the import script before submitting them.

Start with development passages. The project lead should keep test labels separate from people developing the extraction methods. Do not use test examples to revise the labeling rules or improve a system.

## Words used in this guide

| Word | Meaning |
|---|---|
| Annotation | A label or note you add while reading. |
| Passage | A piece of interview text selected for review. |
| Focal text | The specific piece of text you are responsible for labeling in the current row. |
| Context | Nearby conversation that helps explain the focal text. |
| Turn | One block of speech assigned to a speaker in the processed transcript. |
| Claim | One instance of a person's or group's contribution described in the interview. |
| Span | An exact piece of transcript text, identified by its start and end character positions. |
| Canonical text | The project's fixed, cleaned version of an interview transcript. All evidence positions refer to this version. |
| Adjudication | A review in which the team resolves uncertain cases or disagreements. |
| Development set | Passages used while developing methods and refining the labeling rules. |
| Test set | Passages reserved for final evaluation after the rules and methods are fixed. |
| Gold labels | Labels that have passed human review and are ready to use as a reference for evaluation. |

## Your three spreadsheets

Each set has three CSV files. For development, use `development_passages.csv`, `development_claims.csv`, and `development_spans.csv`. The test files have the same names with `test_` instead of `development_`.

| Spreadsheet | One row represents | What you do |
|---|---|---|
| Passages | One passage to review | Decide whether it contains a contribution assigned to that passage. Record your status, notes, and time. |
| Claims | One contribution | Record who contributed, what they did, and how the interview describes it. |
| Spans | One exact quotation | Record evidence, a contributor mention, or extra context, with its transcript positions. |

The files connect through IDs:

- `passage_id` identifies the passage. Copy it exactly from the passages spreadsheet.
- `annotator_id` identifies you. Use the same team-assigned ID in all three spreadsheets.
- `claim_id` identifies a contribution. For example, replace `PASSAGE_ID` in `PASSAGE_ID:c01` with the actual passage ID. Use `:c02` for a second claim in that passage.
- `span_id` identifies a quotation within a claim. For example, use `s01`, `s02`, and so on, without reusing an ID within the same claim.

A passage can have several claims. A claim can have several spans. Do not change IDs after other rows refer to them.

### Opening and saving the spreadsheets

Open/import CSV files using UTF-8 encoding. Treat ID and text columns as text, and turn on text wrapping. A cell may contain multiple lines; that is expected. Save your edited files as CSV.

Keep all six files, all original columns in their original order, and all passage rows, including rows you have not reviewed. You may add claim and span rows as needed. Do not rename columns.

CSV files do not enforce the allowed labels while you type. Copy the exact label spellings below; the import script checks them later.

### Previewing a range of passages in your IDE

If a JSONL file is too large to open, make a small, readable preview. You do not need to open the full `passages.jsonl` file for labeling; use your assigned development/test spreadsheets or selected passage files.

Run this from the repository root to preview **records 5 through 10, including both endpoints**:

```bash
python3 - <<'PY'
import json
from itertools import islice
from pathlib import Path

source = Path("annotation_data/development_passages.jsonl")
start_row = 5
end_row = 10
output = Path(f"annotation_data/{source.stem}_preview_{start_row}-{end_row}.json")

if not 1 <= start_row <= end_row:
    raise ValueError("Use row numbers starting at 1, with end_row >= start_row.")

with source.open(encoding="utf-8") as handle:
    records = [json.loads(line) for line in islice(handle, start_row - 1, end_row)]

if len(records) != end_row - start_row + 1:
    raise ValueError("The requested range extends past the end of the file.")

with output.open("x", encoding="utf-8") as handle:
    json.dump(records, handle, indent=2, ensure_ascii=False)
    handle.write("\n")

print(f"Saved {len(records)} passages to {output}")
PY
```

Open `annotation_data/development_passages_preview_5-10.json` in your IDE. Change `start_row` and `end_row` for another assignment. Change `source` to `annotation_data/test_passages.jsonl` for test passages, or `annotation_data/passages.jsonl` to inspect the full passage inventory. The command reads through the file without loading the full inventory into memory and refuses to overwrite an existing preview; choose another output filename if needed.

These numbers count JSONL records starting at **1**. They are not passage IDs or transcript character positions. A range in `passages.jsonl` does not identify the same passages as that range in `development_passages.jsonl`. Confirm the source filename and assigned `passage_id` values with the project lead. If counting spreadsheet rows, exclude the column-header row: record 5 corresponds to spreadsheet row 6 when the order is unchanged.

The preview uses `.json` because it is a formatted array spread across multiple lines. Keep the original `.jsonl` files unchanged. The preview is for reading; record your annotations in your own CSV copies.

### Understanding the fields in a JSON passage preview

The preview is a list of passage records. Each record contains the fields below. **`null` means no value has been entered or assigned.** An empty string (`""`) is a blank text value; an empty list (`[]`) has no entries.

Start by reading `focal_text`, then use `conversation` to understand who is speaking and what is happening around it. Record your decisions in your CSV copy, not in the preview.

| Field | Meaning |
|---|---|
| `passage_id` | Unique ID for this passage. Use it to link passage, claim, and span rows. |
| `interview_id` | ID of the interview this passage comes from. |
| `split` | Dataset assignment: `development` or `test`. |
| `text_sha256` | A fingerprint used to check that the full canonical transcript has not changed. You do not need to interpret or edit it. |
| `focal_text` | The specific text you are responsible for labeling in this record. |
| `focal_start`, `focal_end` | Start and end character positions of the focal text in the full canonical transcript. |
| `context_start`, `context_end` | Start and end character positions of the surrounding context in the full canonical transcript. |
| `independent_reviews_required` | Number of independent reviews required for the passage. The current packet uses `2` for every passage. |
| `conversation` | Readable context with speaker labels, turn IDs, and character positions added for display. Do not measure quotation positions in this display. |
| `parser_warnings` | Potential problems detected while processing the transcript. Blank means none were flagged, not that the parsing is guaranteed correct. |
| `annotator_id` | Your team-assigned annotator ID; initially `null`. |
| `status` | Review progress: `unreviewed`, `complete`, or `needs_adjudication`. |
| `contribution_present` | `true` if a contribution belongs to this focal passage, `false` if reviewed and none found, or `null` if undecided. |
| `notes` | Your comments, questions, or concerns about the passage. |
| `elapsed_seconds` | Time spent labeling the passage, in seconds. Initially `null`. |
| `context_text` | The canonical surrounding text, without the display labels added in `conversation`. |
| `turns` | A list of speaking turns included in the context. Each entry has the fields described below. |
| `focal_turn_index` | Position of the turn containing the focal text in the full interview, counting from 0. It is not an index into the shorter `turns` list in this preview. |

Each entry inside `turns` contains:

| Field | Meaning |
|---|---|
| `turn_index` | Position of the turn in the full interview, counting from 0. |
| `turn_id` | Unique ID for the turn. Copy this into `speaker_turn_ids` when recording a claim supported by that turn. |
| `speaker_label` | Speaker label extracted from the source transcript. It may be missing or incorrect; flag problems rather than guessing. |
| `speaker_identity.role` | Automatically matched role, such as `interviewee`, `interviewer`, or `unresolved`. Review uncertain attribution. |
| `speaker_identity.name` | Matched name, when available. This field is inside the `speaker_identity` object. |
| `text` | The canonical text for this turn. |
| `start`, `end` | Character positions of the turn in the full canonical transcript. |

All character ranges count from **0** and exclude the character at `end`. Turn indexes also start at 0, but they count turns rather than characters. Neither is a spreadsheet row number.

## How to label one passage

### 1. Read the focal text and the conversation

Find the row in the passages spreadsheet. Read `focal_text`, then read `conversation` for context. The conversation includes speaker labels and turn IDs.

The default view includes the full focal turn and two neighboring turns on each side. A long turn may be divided into several focal pieces. If you need more context, ask the project lead to retrieve it from `interviews.jsonl`. Evidence may come from outside the displayed window, but you must still record its exact transcript positions.

Keep questions, denials, uncertain statements, notes, and unnamed contributors in view. Do not guess a speaker's identity when the transcript does not establish it. Automatic speaker labels can be wrong; flag problems for review.

### 2. Decide which contributions belong to this passage

Label all contributions assigned to the focal text. Do not label a contribution merely because it appears somewhere in the surrounding conversation.

To prevent the same contribution from being counted in overlapping windows, use this rule:

**Choose the smallest set of evidence quotations needed to support the claim. The claim belongs to the focal passage containing the start of the last of those quotations in transcript order.**

For example, one turn says “Maria worked in our laboratory.” A later turn says “She built the detector.” If both quotations are necessary to identify Maria and her work, the claim belongs to the focal passage containing the beginning of the second quotation. Link both necessary quotations as evidence. Record any other useful background as `additional_context`.

A job word such as “technician” or a verb such as “built” is a reason to read carefully, not an automatic positive label. Follow the team's agreed rules about what counts as scientific work.

### 3. Fill in the passage decision

Only edit these columns in the passages spreadsheet:

| Column | What to enter |
|---|---|
| `annotator_id` | Your team-assigned ID. |
| `status` | `unreviewed` if untouched; `complete` if finished; `needs_adjudication` if it needs team review. |
| `contribution_present` | `true` if at least one contribution belongs to this passage; `false` if you finished reviewing and found none; blank if unresolved. |
| `notes` | Questions, problems, or reasons the passage needs review. |
| `elapsed_seconds` | Time spent reviewing the passage, in seconds. Use a nonnegative number. |

Leave source text, IDs, offsets, speaker information, and `independent_reviews_required` unchanged. The importer normalizes review counts from older packets to two while preserving submitted annotation fields.

A completed positive needs at least one fully specified claim with evidence. A completed negative has `false` and no populated claim rows. An unreviewed passage is not a negative example.

If your interpretation is unfinished, use `needs_adjudication` and explain the problem in passage notes. Leave incomplete claim/span rows as blank starter rows until they can be completed; partially filled claim/span rows will fail import. If a full claim is ready but still needs review, it can be recorded with the passage marked `needs_adjudication` and `contribution_present=true`.

### 4. Add one claim row per contribution

The claims spreadsheet already has a blank starter row for each passage. A starter row is not a positive label. Fill it only when recording a contribution; add rows for additional claims. For a second contribution in the same passage, add another row with the same `passage_id` and `annotator_id`, and a new `claim_id` ending in `:c02` (then `:c03` for a third contribution, and so on). Leave starter rows empty apart from `passage_id` for negatives or unfinished work.

Use the actual CSV column names below. Leave optional unknown text fields blank rather than typing the word `null`.

| Column | What to enter |
|---|---|
| `passage_id`, `annotator_id`, `claim_id` | The IDs linking this claim to the passage and to you. |
| `contributor_reference_status` | How the contributor is identified; use the choices below. |
| `contributor_name` | A name only if supported by the text. Otherwise leave blank. A name is not required for a positive claim. |
| `contribution_description` | A short description in your own words of what the person or group did. Required. Do not add unsupported details. |
| `contribution_type` | The kind of work; use the choices below. Required. |
| `explicitness` | How directly the text describes the contribution; use the choices below. Required. |
| `speaker_turn_ids` | IDs of the turns containing the claim. Copy from the conversation labels. Separate multiple IDs with semicolons. Required. |
| `reported_source` | A person or source quoted or reported by the speaker, if identifiable. Otherwise leave blank. This may differ from the person currently speaking. |
| `self_vs_other` | `self` if the speaker describes their own contribution; `other` for someone else's; `mixed` for both; `uncertain` if unclear. |
| `context_requirement` | `sentence_local` if one sentence is enough; `within_turn` if more of the same turn is needed; `cross_turn` if multiple turns are needed; `uncertain` if unclear. |
| `certainty_notes` | Explain uncertain identity, weak evidence, category overlap, or attribution problems. |

#### How the contributor is identified

Choose one value for `contributor_reference_status`:

| Value | Meaning |
|---|---|
| `named_individual` | The contributor is identified by name. |
| `resolved_pronoun_reference` | A pronoun such as “she” identifies the contributor, and context establishes who it refers to. |
| `unnamed_individual` | One person is described without a name, such as “our technician.” |
| `unnamed_group` | A group is described without identifying individual members, such as “the shop staff.” |
| `uncertain_identity` | You cannot confidently determine the contributor's identity or reference. Explain in notes. |

#### Kind of contribution

Choose one value for `contribution_type`. These are provisional examples; use the boundaries agreed during the practice round.

| Value | Typical work |
|---|---|
| `intellectual` | Developing ideas, methods, interpretations, or research questions. |
| `technical` | Building, maintaining, calibrating, or operating equipment or technical systems. |
| `organizational` | Coordinating people, resources, projects, or research activities. |
| `administrative` | Handling paperwork, records, scheduling, or similar administrative tasks. |
| `support_care` | Providing support or care that helps scientific work happen. The team must agree on inclusion rules. |
| `other` | Clear qualifying work that does not fit the other types. Explain it. |
| `uncertain` | The work cannot yet be confidently classified. Explain why. |

#### How directly the work is described

Choose one value for `explicitness`. The team must agree on how to handle overlap before the main round.

| Value | Starting interpretation |
|---|---|
| `explicit_role` | The text directly gives a role, such as “our technician.” Whether that role alone qualifies must follow the team's inclusion rules. |
| `explicit_contribution` | The text directly says what someone did, such as “Maria built the detector.” |
| `implicit_contribution` | The text supports a contribution indirectly rather than directly stating the task. Explain the reasoning. |
| `context_dependent_contribution` | Surrounding text is needed to understand the contribution or who made it. |

#### Who is making the statement, and what kind of statement is it?

The following are separate columns, not one combined field. Enter `true` for each label that applies and `false` for labels that do not. More than one may apply. Blank is allowed while unresolved. If none applies, explain in `certainty_notes`.

| Column | Meaning |
|---|---|
| `interviewee_assertion` | The interviewee makes the statement. |
| `interviewer_question` | The contribution appears in an interviewer question. |
| `quoted_reported_statement` | The speaker quotes or reports someone else's statement. |
| `uncertainty_speculation` | The contribution is described tentatively or speculatively. |
| `negation` | The statement denies a contribution or says it did not happen. |

A question is not automatically an interviewee's assertion. “Did Maria build it?” is different from “Maria built it.” Likewise, “Maria did not build it” does not affirm that she did.

During the practice round, the team must decide whether questions and denials are treated as negative examples or as separately labeled claim mentions. Apply that rule consistently and preserve the statement's status. Do not silently turn a question, denial, or guess into an affirmative contribution.

The interview-level `field_interviewer` metadata records the interviewer listed in the source. It does not establish who speaks every statement. Keep it alongside interview and turn IDs; do not replace turn-level attribution with it.

### 5. Add exact quotations in the spans spreadsheet

The spans table records the exact interview text supporting each claim and its character positions in the transcript. It links evidence and contributor mentions to claims so others can check who contributed and what the interview says they did.

Record one continuous quotation per row. Add rows when a claim needs multiple quotations. For multiple spans in the same passage, add rows with the same `passage_id` and `annotator_id`, use the `claim_id` of the claim each span supports, and assign a different `span_id` within each claim (such as `s01`, `s02`, and so on). Each row needs `passage_id`, `annotator_id`, `claim_id`, a distinct `span_id`, `span_type`, `start`, `end`, and `text`.

| `span_type` | What to quote |
|---|---|
| `evidence` | The smallest exact quotation or set of quotations needed to support the claim. Every claim needs at least one evidence span. |
| `contributor_mention` | Words referring to the contributor, including a name, description, or pronoun. |
| `additional_context` | Extra text that helps explain identity, attribution, or context. |

Copy evidence exactly, including punctuation and spaces. Do not correct spelling, paraphrase, or join separate quotations into a single span. Put your paraphrase in `contribution_description` instead. If a pronoun is resolved using surrounding text, preserve the relevant supporting context too.

#### What start and end positions mean

Positions refer to the full interview's canonical `text` in `interviews.jsonl`. They are Python Unicode character positions, not byte positions or positions in the original HTML.

- Counting starts at **0**.
- `start` is the position of the first character included.
- `end` is the position immediately after the last character included.

For the toy transcript `Maria built it.`, the quotation `built` has `start=6` and `end=11`.

The technical check is:

```python
interview_text[start:end] == quotation
```

**Do not count positions in the spreadsheet's displayed `conversation`.** That display adds speaker labels and position information that are not part of the canonical text. If measuring positions in the stored `context_text`, add `context_start` to both positions to obtain full-transcript positions.

Capture exact quotations during labeling. Use the helper below to calculate positions, or ask the project lead for help during adjudication; every populated span must have correct positions before import. If the same words appear more than once, note which occurrence you mean, including the relevant turn ID. Do not guess a position just to fill the cell.

#### Calculate quotation positions with the helper script

You do not need to count characters yourself. From the repository root, run:

```bash
python3 scripts/find_span.py --passage-id 404511:p00055740-00056720
```

When prompted, paste the exact quotation (for example, `Roger Miller`) and press Enter. Do not add surrounding quotation marks. Replace the passage ID when working on another passage. The helper searches the passage's displayed context in the full canonical transcript and prints `start`, `end`, exact `text`, turn IDs, and nearby text. For `Roger Miller` in this example, the positions are `56333` and `56345`.

Copy the chosen match's `start`, `end`, and exact text into your spans row, along with the passage, annotator, claim, span IDs, and span type. The helper does not edit any files. If it finds several matches, use the turn IDs and nearby text to choose the correct occurrence; do not automatically choose the first.

If there is no match, check punctuation, spaces, curly quotation marks, and line breaks. To search outside the displayed context, add `--whole-interview`. For a quotation containing multiple lines, save only the exact quotation in a UTF-8 text file and add `--quote-file quotation.txt`; any trailing newline in that file is part of the search. Use `--source` if your annotation data is in a different folder.

Do not edit the canonical transcript to make a quotation match. Changes would invalidate existing evidence positions and source checksums.

### A simple worked example

This is invented text, not an example taken from the dataset:

> Maria built the detector.

Assume this whole sentence is the focal passage and the speaker is describing another person's work. A claim could use:

- `contributor_reference_status`: `named_individual`
- `contributor_name`: `Maria`
- `contribution_description`: `Built the detector`
- `contribution_type`: `technical`
- `explicitness`: `explicit_contribution`
- `self_vs_other`: `other`
- `context_requirement`: `sentence_local`

An evidence span could quote `Maria built the detector.` A contributor-mention span could quote `Maria`. Both link to the same claim. Use the real passage and turn IDs, your annotator ID, the appropriate source-status labels, and the actual full-transcript positions when doing real annotation.

## Independent review and disagreements

Every development and test passage must be reviewed independently by at least two people. [ANNOTATION_ASSIGNMENTS.csv](ANNOTATION_ASSIGNMENTS.csv) lists the two assigned annotators for each passage in `annotator_1` and `annotator_2`. Review passages in separate copies, and do not look at each other's labels before submitting your own.

Keep both original judgments. The team should measure agreement before resolving disagreements. Save the adjudicated decision separately rather than overwriting the independent judgments. Rare or difficult cases may receive extra review; record that separately from the two assigned independent reviews.

## Checking and submitting your spreadsheets

Before importing, check that:

- Completed passage rows have your annotator ID and a `true` or `false` decision.
- Every positive passage has at least one claim; negatives have none.
- Every claim has the required fields and at least one exact evidence span.
- All IDs match across the three tables, including your annotator ID.
- Evidence belongs to the correct focal passage under the claim-assignment rule.
- Every populated span has exact text and correct start/end positions.
- Unresolved questions are explained in notes.
- All six CSV files and their original columns and passage rows are present.

Run from the repository root. Replace the example folder with your own edited CSV folder:

```bash
python3 scripts/import_annotation_csv.py \
  --csv-dir annotation_data/hannah_csv \
  --output annotation_data/hannah_completed
```

For the original default CSV folder, the command is:

```bash
python3 scripts/import_annotation_csv.py \
  --csv-dir annotation_data/csv \
  --output annotation_data/completed
```

Use a separate output folder per annotator and a new or empty output folder for each import. Partly reviewed batches are allowed; untouched passages stay unreviewed. A starter row with only `passage_id` is skipped. Other partially filled claim/span rows cause an error.

The script checks IDs, allowed labels, protected source fields, positive/negative consistency, evidence placement, turn IDs, and quotations against the full transcripts. Read and fix reported errors, then rerun. Passing these checks confirms the file structure and text links; human review is still needed to approve the interpretations.

A successful import creates six JSONL tables and `import_manifest.json`. It leaves the source files and edited CSVs unchanged. CSV edits do not automatically update JSONL files; import is a separate step.

To make new review spreadsheets from a successful import:

```bash
python3 scripts/export_annotation_csv.py \
  --source annotation_data/completed \
  --output annotation_data/review_csv
```

This preserves existing claims and spans and adds blank starter rows only where needed. Use your actual completed folder if it has a different name. The exporter will not overwrite existing CSV files.

## Reference for the project lead: setup and generated files

Annotators working with prepared spreadsheets can skip this section.

### Run the preparation pipeline

Run from the repository root:

```bash
python3 -m pip install -r requirements.txt
python3 scripts/prepare_annotations.py
python3 scripts/export_annotation_csv.py
python3 -m unittest discover -s tests
```

The default input is `data/raw_data/all_json_2024Sep24.json`. Use `--input` for another input file. Use a new output folder for each preparation run; existing annotation directories are not overwritten. When using a different preparation folder, point the exporter at it with `--source` and choose a fresh CSV folder with `--output`.

Preparation options include `--output`, `--seed`, `--random-per-split`, `--candidate-per-split`, `--test-fraction`, `--max-chars`, and `--context-turns`.

By default, each split receives up to 75 randomly selected passages and 75 passages selected using work-related words. Overlap is removed, so the total is at most 300 passages across development and test. This is a starting workload, not proof that the sample is large enough. Time the practice round before setting the final workload.

The raw export stays unchanged. It has an incomplete ending; the reader processes only complete records before the error. The manifest records the failure and how much was processed. Obtain a complete source export before claiming that this covers the full collection.

### Reproduce the corpus and sampling statistics

Run from the repository root with the original preparation manifest and matching interview, selected passage, and full passage inventory files:

```bash
python3 scripts/summarize_benchmark.py --source annotation_data --assignments ANNOTATION_ASSIGNMENTS.csv --output results
```

The script streams the transcripts and full passage inventory and checks the inventory counts against the manifest. Table 7 pools the individual passage lengths across both splits before taking medians. The [Markdown tables](results/corpus_statistics.md) and [JSON statistics](results/corpus_statistics.json) describe the Autumn 2026 preparation snapshot. The [public preparation summary](results/preparation_summary.json) records its source checksum, parameters, aggregate totals, and input error. Its review-fraction parameter records historical preparation settings. The current workflow requires two reviews for every selected passage.

See the [worked annotation example](examples/worked_annotation/README.md) to localize and import a cross-turn claim from interview 92016 using the prepared AIP data.

### What each generated file contains

Files below are under `annotation_data/` unless another path is shown. JSONL means one JSON record per line.

| File | Contents |
|---|---|
| `interviews.jsonl` | Each interview's original metadata and HTML, canonical text, speaker turns, source record positions, split, and parser warnings. |
| `passages.jsonl` | All focal passages from the processed transcripts, with neighboring context. This is the pool from which passages are sampled. |
| `development_passages.jsonl` | Selected development passages, context, turn information, and annotation fields. |
| `test_passages.jsonl` | The equivalent selected test passages. |
| `development_claims.jsonl` | Development contribution claims. Empty before human annotation. |
| `test_claims.jsonl` | Test contribution claims. Empty before human annotation. |
| `development_spans.jsonl` | Development evidence, contributor mentions, and extra context spans. Empty before human annotation. |
| `test_spans.jsonl` | The equivalent spans for test claims. Empty before human annotation. |
| `manifest.json` | Source checksum, preparation settings, parsing issues, split assignments, sampling counts, and passage selections. Keep this out of blind annotator packets because it reveals how passages were selected. |
| `csv/development_passages.csv` | Editable development passage-review table. |
| `csv/test_passages.csv` | Editable test passage-review table. |
| `csv/development_claims.csv` | Editable development claim table with starter rows. |
| `csv/test_claims.csv` | Editable test claim table with starter rows. |
| `csv/development_spans.csv` | Editable development quotation/position table with starter rows. |
| `csv/test_spans.csv` | Editable test quotation/position table with starter rows. |

Imported claims use the same flat columns as the CSV files. Source-status labels are separate true/false/blank fields; turn IDs are separated by semicolons. Quotations are separate span rows, not nested inside claims. In older conceptual descriptions, `contributor.reference_status` means `contributor_reference_status`, and `contributor.name` means `contributor_name`. Contributor mentions, evidence, and extra context all live in the spans table.

### How transcripts are processed

Speaker headings are removed from canonical text but kept as labels. Paragraph breaks become two newline characters. HTML formatting is removed, HTML text is decoded, and extra block whitespace is collapsed. Original HTML remains available for checking.

A short heading ending in a colon is provisionally treated as a speaker label. Other headings and unlabeled text are retained with unknown attribution. Name matching is cautious, but automatic parsing does not resolve every pronoun, quotation, or speaker identity. Review flagged interviews and a sample of apparently clean interviews before finalizing the dataset.

Focal passages divide every turn, including long turns split at whitespace. No text should be dropped simply because it is a question, negative, uncertain statement, note, or has missing metadata.

## Reference for the project lead: keeping the evaluation fair

### Keep sampling groups separate

Random selection gives every focal passage within a split an equal chance, including passages without the search words. Word-based selection adds likely work descriptions but tends to favor explicit wording. The manifest records both memberships if a passage is selected by both methods.

Longer interviews contain more passages and therefore have more chances to be selected. Results describe passage-level performance, not an average giving every interview equal weight.

Report random and word-selected results separately. Do not treat their pooled results as a collection-wide recall estimate. To measure how many real contributions a candidate-selection method misses, examine the manually identified positives in the random sample. Preserve population and sample counts for this purpose.

The project plan also calls for meaning-based retrieval and, after the pilot, targeted sampling of rare indirect contributions. These are future additions to the initial word-based sampling. For any added samples, preserve IDs, selection method/version, the pool sampled from, and selection probabilities. Keep their origins separate rather than silently mixing them into the random sample.

### Check separation between development and test

Split assignments are reproducible: they use interviewee metadata and a seed. Sessions with the same normalized interviewee-name string stay together. Different spellings or aliases for the same person may still cross the boundary; check them before fixing the splits. Shared projects and related people are not automatically linked across interviews.

The test fraction applies to interviewee groups, so it will not produce exactly that fraction of passages. Keep test labels and test-driven rule changes out of method development.

### Finalize rules and review before evaluation

Before the main annotation round, fix the handbook, source checksum, text-cleaning rules, split assignments, and rule assigning claims to focal passages.

When comparing systems, give them the same focal passages, the same access to context, and the same required output fields. Measure independent annotator agreement before adjudication. Assess contribution detection, contributor identity, contribution type, explicitness, evidence, and speaker/source attribution separately.

Before releasing reference labels, review required fields, evidence validity, source-status labels, duplicate claims, and unresolved cases. Imported files are not automatically a finished benchmark: they still need human review and final decisions.
