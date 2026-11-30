#!/usr/bin/env python3
"""Validate edited CSV tables and write a new set of linked annotation JSONL tables."""
import argparse
import csv
import math
from pathlib import Path
from export_annotation_csv import (SPLITS, TABLES, BOOL_FIELDS, INT_FIELDS, read_jsonl, write_jsonl)

EDITABLE = {'annotator_id', 'status', 'contribution_present', 'notes', 'elapsed_seconds'}
CHOICES = {
 'status': {'unreviewed', 'complete', 'needs_adjudication'},
 'contributor_reference_status': {'named_individual', 'resolved_pronoun_reference', 'unnamed_individual', 'unnamed_group', 'uncertain_identity'},
 'contribution_type': {'intellectual', 'technical', 'organizational', 'administrative', 'support_care', 'other', 'uncertain'},
 'explicitness': {'explicit_role', 'explicit_contribution', 'implicit_contribution', 'context_dependent_contribution'},
 'self_vs_other': {'self', 'other', 'mixed', 'uncertain'},
 'context_requirement': {'sentence_local', 'within_turn', 'cross_turn', 'uncertain'},
 'span_type': {'evidence', 'contributor_mention', 'additional_context'},
}


def load_csv(path, table):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != TABLES[table]:
            raise ValueError(f'{path}: unexpected columns')
        output = []
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f'{path}: malformed row')
            if not any(row.values()):
                continue
            # Ignore only completely blank claim/span starter rows (passage_id may be set).
            if table != 'passages' and not any(v for k,v in row.items() if k != 'passage_id'):
                continue
            for key, val in row.items():
                if key in BOOL_FIELDS:
                    if val.casefold() not in ('', 'true', 'false'):
                        raise ValueError(f'{path}: {key} must be true/false/blank')
                    row[key] = None if not val else val.casefold() == 'true'
                elif key in INT_FIELDS:
                    row[key] = int(val) if val else None
                elif key == 'elapsed_seconds':
                    row[key] = float(val) if val else None
                    if row[key] is not None and (not math.isfinite(row[key]) or row[key] < 0):
                        raise ValueError('Invalid elapsed_seconds')
                elif key in CHOICES and val and val not in CHOICES[key]:
                    raise ValueError(f'{path}: invalid {key}: {val}')
            output.append(row)
        return output


def import_csv(source, csv_dir, output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError('Choose a new/empty output directory')
    data = {}
    for split in SPLITS:
        original = {r['passage_id']: r for r in read_jsonl(source/f'{split}_passages.jsonl')}
        passages = load_csv(csv_dir/f'{split}_passages.csv', 'passages')
        if len(passages) != len(original) or {r['passage_id'] for r in passages} != set(original):
            raise ValueError(f'{split}: passage IDs changed, missing, or duplicated')
        for row in passages:
            base = original[row['passage_id']]
            review_key = 'independent_reviews_required'
            for key in TABLES['passages']:
                if key == review_key and row[key] in (1, 2) and base[key] in (1, 2):
                    # Older annotator copies and prepared packets used the legacy count of one.
                    row[key] = 2
                elif key not in EDITABLE and row[key] != base[key]:
                    raise ValueError(f'Protected passage field changed: {key}')
            if row['status'] == 'complete' and (row['contribution_present'] is None or not row['annotator_id']):
                raise ValueError('Completed passages need a decision and annotator ID')
            row.update({k:v for k,v in base.items() if k not in TABLES['passages']})
        pmap = {r['passage_id']:r for r in passages}
        claims = load_csv(csv_dir/f'{split}_claims.csv', 'claims')
        cmap = {}
        for row in claims:
            key = (row['passage_id'], row['annotator_id'], row['claim_id'])
            if not all(key) or key in cmap or key[0] not in pmap:
                raise ValueError('Claim IDs/annotator IDs missing, duplicated, or unlinked')
            passage = pmap[key[0]]
            if row['annotator_id'] != passage['annotator_id'] or passage['contribution_present'] is not True:
                raise ValueError('Claim must link to same annotator and a positive passage')
            for field in ['contributor_reference_status', 'contribution_description', 'contribution_type', 'explicitness', 'speaker_turn_ids', 'self_vs_other', 'context_requirement']:
                if not row[field]:
                    raise ValueError(f'Claim missing {field}; use uncertain where appropriate')
            # Additional turns outside packet context are checked against interviews below.
            cmap[key] = row
        spans = load_csv(csv_dir/f'{split}_spans.csv', 'spans')
        span_ids = set()
        evidence = {key: [] for key in cmap}
        for row in spans:
            key = (row['passage_id'], row['annotator_id'], row['claim_id'])
            sid = (*key, row['span_id'])
            if key not in cmap or not row['span_id'] or sid in span_ids:
                raise ValueError('Span has missing/duplicate ID or unknown claim')
            span_ids.add(sid)
            if row['span_type'] not in CHOICES['span_type'] or row['start'] is None or row['end'] is None or not row['text']:
                raise ValueError('Span needs type, offsets, and exact text')
            if row['span_type'] == 'evidence':
                evidence[key].append(row)
        for key, row in cmap.items():
            if not evidence[key]:
                raise ValueError('Every claim requires evidence')
            anchor = max(s['start'] for s in evidence[key])
            p = pmap[key[0]]
            if not p['focal_start'] <= anchor < p['focal_end']:
                raise ValueError('Claim evidence anchor must belong to focal passage')
        for p in passages:
            if p['contribution_present'] is True and not any(key[0] == p['passage_id'] for key in cmap):
                raise ValueError('Positive passage needs at least one claim')
        data[split] = (passages, claims, spans)
    # Stream interviews once; validate against full canonical text, including expanded context.
    needed = {p['interview_id']:p['text_sha256'] for ps,_,_ in data.values() for p in ps}
    found = set()
    import json
    import hashlib
    with (source/'interviews.jsonl').open(encoding='utf-8') as f:
        for line in f:
            doc = json.loads(line)
            iid = doc['interview_id']
            if iid not in needed:
                continue
            found.add(iid)
            if hashlib.sha256(doc['text'].encode()).hexdigest() != needed[iid]:
                raise ValueError('Source transcript checksum mismatch')
            turn_ids = {t['turn_id'] for t in doc['turns']}
            for passages, claims, spans in data.values():
                pids = {p['passage_id'] for p in passages if p['interview_id'] == iid}
                for row in claims:
                    if row['passage_id'] in pids and not set(x.strip() for x in row['speaker_turn_ids'].split(';')) <= turn_ids:
                        raise ValueError('Unknown speaker turn ID')
                for row in spans:
                    if row['passage_id'] in pids:
                        a,b = row['start'],row['end']
                        if not 0 <= a < b <= len(doc['text']) or doc['text'][a:b] != row['text']:
                            raise ValueError(f'Invalid evidence coordinates/text: {row["span_id"]}')
    if found != set(needed):
        raise ValueError('Missing source interview')
    output.mkdir(parents=True, exist_ok=True)
    for split, tables in data.items():
        for table, rows in zip(TABLES, tables):
            write_jsonl(output/f'{split}_{table}.jsonl', rows)
    (output/'import_manifest.json').write_text(json.dumps({'source':str(source.resolve()), 'csv_directory':str(csv_dir.resolve()), 'validation':'passed'}, indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('annotation_data'))
    parser.add_argument('--csv-dir', type=Path, default=Path('annotation_data/csv'))
    parser.add_argument('--output', type=Path, default=Path('annotation_data/completed'))
    args = parser.parse_args()
    import_csv(args.source, args.csv_dir, args.output)
    print(f'Validated annotation tables written to {args.output}')


if __name__ == '__main__':
    main()
