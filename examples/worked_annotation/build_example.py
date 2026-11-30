#!/usr/bin/env python3
"""Build the worked annotation packet from the local prepared AIP snapshot."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from export_annotation_csv import export, write_jsonl


PASSAGE_ID = '92016:p00018676-00019575'
TURN_IDS = ('92016:t00039', '92016:t00041')
SPANS = (
    ('s01', 'contributor_mention', TURN_IDS[0], 18316, 18320),
    ('s02', 'evidence', TURN_IDS[0], 18316, 18386),
    ('s03', 'evidence', TURN_IDS[1], 18676, 18793),
)


def find_record(path, field, value):
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            if line.strip():
                record = json.loads(line)
                if record[field] == value:
                    return record
    raise ValueError(f'{value} was not found in {path}')


def build(source, output):
    passage = find_record(source / 'development_passages.jsonl', 'passage_id', PASSAGE_ID)
    interview = find_record(source / 'interviews.jsonl', 'interview_id', passage['interview_id'])
    if interview['text_sha256'] != passage['text_sha256']:
        raise ValueError('The passage and interview came from different preparation snapshots')
    text = interview['text']
    turns = {turn['turn_id']: turn for turn in interview['turns']}
    annotation_key = {'passage_id': PASSAGE_ID, 'annotator_id': 'worked-example', 'claim_id': 'c01'}
    spans = []
    for span_id, kind, turn_id, start, end in SPANS:
        turn = turns[turn_id]
        if not turn['start'] <= start < end <= turn['end']:
            raise ValueError(f'{span_id} falls outside {turn_id}')
        spans.append(dict(annotation_key, span_id=span_id, span_type=kind,
                          start=start, end=end, text=text[start:end]))

    claim = dict(annotation_key, contributor_reference_status='unnamed_group',
                 contribution_description='The group measured the background at a remote site.',
                 contribution_type='technical', explicitness='explicit_contribution',
                 speaker_turn_ids='; '.join(TURN_IDS), self_vs_other='other',
                 context_requirement='cross_turn', interviewee_assertion=True,
                 uncertainty_speculation=False)
    passage.update(independent_reviews_required=2, annotator_id=annotation_key['annotator_id'],
                   status='complete', contribution_present=True, notes='', elapsed_seconds=None)

    packet = output / 'source'
    packet.mkdir(parents=True)
    write_jsonl(packet / 'interviews.jsonl', [
        {'interview_id': interview['interview_id'], 'text': text, 'turns': interview['turns']}
    ])
    for table, rows in [('passages', [passage]), ('claims', [claim]), ('spans', spans)]:
        write_jsonl(packet / f'development_{table}.jsonl', rows)
        write_jsonl(packet / f'test_{table}.jsonl', [])
    export(packet, output / 'csv')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('annotation_data'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error('Choose a new or empty output directory')
    build(args.source, args.output)


if __name__ == '__main__':
    main()
