#!/usr/bin/env python3
"""Export the three annotation JSONL tables per split to editable CSV tables."""
import argparse
import csv
import json
from pathlib import Path

SPLITS = ('development', 'test')
PASSAGE_FIELDS = ['passage_id', 'interview_id', 'split', 'text_sha256', 'focal_start',
                  'focal_end', 'focal_text', 'context_start', 'context_end',
                  'conversation', 'parser_warnings', 'independent_reviews_required',
                  'annotator_id', 'status', 'contribution_present', 'notes', 'elapsed_seconds']
CLAIM_FIELDS = ['passage_id', 'annotator_id', 'claim_id', 'contributor_reference_status',
                'contributor_name', 'contribution_description', 'contribution_type',
                'explicitness', 'speaker_turn_ids', 'reported_source',
                'interviewee_assertion', 'interviewer_question', 'quoted_reported_statement',
                'uncertainty_speculation', 'negation', 'self_vs_other',
                'context_requirement', 'certainty_notes']
SPAN_FIELDS = ['passage_id', 'annotator_id', 'claim_id', 'span_id', 'span_type', 'start', 'end', 'text']
TABLES = {'passages': PASSAGE_FIELDS, 'claims': CLAIM_FIELDS, 'spans': SPAN_FIELDS}
BOOL_FIELDS = {'contribution_present', 'interviewee_assertion', 'interviewer_question',
               'quoted_reported_statement', 'uncertainty_speculation', 'negation'}
INT_FIELDS = {'focal_start', 'focal_end', 'context_start', 'context_end', 'independent_reviews_required', 'start', 'end'}


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def write_jsonl(path, rows):
    with path.open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False)+'\n')


def passage_record(row):
    """Convert a selected preprocessing passage into the normalized passage table."""
    result = {k: row[k] for k in ['passage_id', 'interview_id', 'split', 'text_sha256',
              'focal_text', 'context_start', 'context_end', 'independent_reviews_required']}
    result.update(focal_start=row['focal']['start'], focal_end=row['focal']['end'],
                  conversation='\n\n'.join(
                      f'[{t["turn_id"]}; chars {t["start"]}:{t["end"]}] {t["speaker_label"] or "UNKNOWN"}:\n{t["text"]}'
                      for t in row['turns']), parser_warnings='; '.join(row['parser_warnings']))
    result.update({k:v for k,v in row['annotation'].items() if k != 'claims'})
    # Preserve canonical context and structural provenance in JSONL, outside editable CSV.
    result.update(context_text=row['context_text'], turns=row['turns'], focal_turn_index=row['focal']['turn_index'])
    return result


def export(source, destination):
    data = {(split, table): read_jsonl(source/f'{split}_{table}.jsonl') for split in SPLITS for table in TABLES}
    paths = [destination/f'{split}_{table}.csv' for split, table in data]
    if any(p.exists() for p in paths):
        raise FileExistsError('CSV outputs already exist; choose a new --output directory')
    destination.mkdir(parents=True, exist_ok=True)
    for (split, table), rows in data.items():
        with (destination/f'{split}_{table}.csv').open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=TABLES[table], extrasaction='ignore')
            writer.writeheader()
            for row in rows:
                writer.writerow({k: str(v).lower() if isinstance(v, bool) else v for k,v in row.items()})
            if table != 'passages':
                populated = {r['passage_id'] for r in rows}
                for passage in data[split, 'passages']:
                    if passage['passage_id'] not in populated:
                        writer.writerow({'passage_id': passage['passage_id']})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('annotation_data'))
    parser.add_argument('--output', type=Path, default=Path('annotation_data/csv'))
    args = parser.parse_args()
    export(args.source, args.output)


if __name__ == '__main__':
    main()
