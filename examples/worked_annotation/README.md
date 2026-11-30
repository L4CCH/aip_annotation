# Worked annotation example

This example reconstructs claim `c01` from the annotation figure using Morrison interview 92016 and its selected development passage `92016:p00018676-00019575`. The completed passage decision is positive. Morrison introduces the unnamed group and the subject of the measurement in turn 39, Gingerich asks a follow-up in turn 40, and Morrison describes the measurement in turn 41. The claim uses `unnamed_group` and `cross_turn`, with evidence linked to turns 39 and 41. The test tables are empty.

| Span | Type | Turn | Start (inclusive) | End (exclusive) |
|---|---|---|---:|---:|
| `s01` | Contributor mention | `92016:t00039` | 18316 | 18320 |
| `s02` | Evidence | `92016:t00039` | 18316 | 18386 |
| `s03` | Evidence | `92016:t00041` | 18676 | 18793 |

The example uses the corpus's full-transcript offsets. Span `s02` ends at the last quoted word because the transcript sentence continues where the figure adds a period. Span `s03` begins at the focal passage start and anchors the claim there.

From the repository root, use the matching local `interviews.jsonl` and `development_passages.jsonl` files to generate the six CSV tables, look up the contributor mention, and validate the packet. The transcript and generated annotations stay in the temporary output directory.

```bash
example_output=$(mktemp -d)
python3 examples/worked_annotation/build_example.py --output "$example_output"
python3 scripts/find_span.py --source "$example_output/source" \
  --passage-id 92016:p00018676-00019575 --quote 'They'
python3 scripts/import_annotation_csv.py --source "$example_output/source" \
  --csv-dir "$example_output/csv" --output "$example_output/validated"
```

The quotation lookup can return more than one result. Choose the occurrence in turn 39 at characters 18316–18320. See `validated/development_claims.jsonl` and `validated/development_spans.jsonl` for the imported records.
