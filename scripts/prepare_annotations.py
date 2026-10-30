#!/usr/bin/env python3
"""Build evidence-preserving annotation packets from the AIP JSON export."""
import argparse
import collections
import hashlib
import json
import random
import re
from pathlib import Path

from bs4 import BeautifulSoup

VERSION = '2.0'
LEXICAL = re.compile(r'\b(technician|secretar\w*|typist|assistant|machinist|engineer\w*|built|construct\w*|maintain\w*|repair\w*|organiz\w*|administr\w*|calculat\w*|calibrat\w*|kept .{0,40} working|without .{0,60} would)\b', re.I)


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def plain(html):
    return BeautifulSoup(html or '', 'html.parser').get_text(' ', strip=True)


def read_records(path, audit):
    # raw_decode recovers ONLY complete objects before an invalid/truncated tail.
    text = path.read_text(encoding='utf-8')
    decoder = json.JSONDecoder()
    pos = len(text) - len(text.lstrip())
    if text[pos:pos+1] != '[':
        raise ValueError('Expected a top-level JSON array')
    pos += 1
    count = 0
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if text[pos:pos+1] == ']':
            if text[pos+1:].strip():
                audit['input_error'] = {'reason': 'Trailing data after array', 'char_offset': pos+1}
            return
        start = pos
        try:
            record, pos = decoder.raw_decode(text, pos)
            if not isinstance(record, dict):
                raise ValueError('Expected interview object')
        except (ValueError, json.JSONDecodeError) as error:
            audit['input_error'] = {'reason': str(error), 'record_index': count,
                                    'record_start_char': start,
                                    'unparsed_characters': len(text)-start}
            return
        count += 1
        yield record, start, pos
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if text[pos:pos+1] == ',':
            pos += 1
        elif text[pos:pos+1] != ']':
            audit['input_error'] = {'reason': 'Missing comma or closing array', 'char_offset': pos}
            return


def parse_transcript(html):
    """Canonical text excludes speaker headings; offsets are Python character indices."""
    soup = BeautifulSoup(html, 'html.parser')
    for node in soup(['script', 'style']):
        node.decompose()
    turns, chunks, warnings = [], [], []
    speaker, paragraphs, cursor = None, [], 0

    def flush():
        nonlocal paragraphs, cursor
        if not paragraphs:
            return
        text = '\n\n'.join(paragraphs)
        if chunks:
            cursor += 2
        start = cursor
        chunks.append(text)
        cursor += len(text)
        turns.append({'turn_index': len(turns), 'speaker_label': speaker,
                      'start': start, 'end': cursor, 'text': text})
        paragraphs = []

    # Leaf text blocks prevent nested <div>/<p> duplication. Preserve unwrapped text too.
    for node in soup.find_all(string=True):
        if node.parent.name in ('script', 'style'):
            continue
        value = str(node)
        if not value.strip():
            continue
        heading = node.find_parent(re.compile(r'^h[1-6]$'))
        if heading:
            if heading.get('data-processed'):
                continue
            heading['data-processed'] = 'yes'
            label = heading.get_text(' ', strip=True)
            flush()
            if label.endswith(':') and len(label) <= 100:
                speaker = label[:-1].strip()
            else:
                speaker = None
                paragraphs.append(label)
                warnings.append('non_speaker_heading')
            continue
        # Accumulate each block once; whitespace collapsed only within each block.
        block = node.find_parent(['p', 'li', 'blockquote', 'td', 'pre'])
        if block:
            # Choose the outermost paragraph-like block so nested inline markup is retained.
            while block.find_parent(['p', 'li', 'blockquote', 'td', 'pre']):
                block = block.find_parent(['p', 'li', 'blockquote', 'td', 'pre'])
            if block.get('data-processed'):
                continue
            block['data-processed'] = 'yes'
            paragraphs.append(re.sub(r'\s+', ' ', block.get_text(' ', strip=True)))
        else:
            paragraphs.append(re.sub(r'\s+', ' ', value.strip()))
    flush()
    if any(t['speaker_label'] is None for t in turns):
        warnings.append('unknown_speaker_text')
    if not any(t['speaker_label'] for t in turns):
        warnings.append('no_speaker_labels')
    text = '\n\n'.join(chunks)
    assert all(text[t['start']:t['end']] == t['text'] for t in turns)
    return text, turns, sorted(set(warnings))


def speaker_identity(label, record):
    if not label:
        return {'role': 'unknown', 'name': None}
    normalized = re.sub(r'[^\w ]', '', label.casefold()).strip()
    matches = []
    for role, key in [('interviewer', 'field_interviewer'), ('interviewee', 'field_interviewee_name')]:
        name = plain(record.get(key, ''))
        tokens = re.findall(r'\w+', name.casefold())
        # Conservative surname/full-name matching, with ambiguous matches left unresolved.
        if normalized and (normalized == name.casefold() or normalized in tokens):
            matches.append({'role': role, 'name': name})
    return matches[0] if len(matches) == 1 else {'role': 'unresolved', 'name': None}


def segments(turns, max_chars):
    # Partition into disjoint focal units; neighboring context is supplied separately.
    for turn in turns:
        start = turn['start']
        while start < turn['end']:
            end = min(start + max_chars, turn['end'])
            if end < turn['end']:
                cut = turn['text'].rfind(' ', start-turn['start'], end-turn['start'])
                if cut > start-turn['start']:
                    end = turn['start'] + cut + 1
            yield {'turn_index': turn['turn_index'], 'start': start, 'end': end}
            start = end


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def dump_line(handle, value):
    handle.write(json.dumps(value, ensure_ascii=False)+'\n')


def main():
    from export_annotation_csv import passage_record
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('data/raw_data/all_json_2024Sep24.json'))
    parser.add_argument('--output', type=Path, default=Path('annotation_data'))
    parser.add_argument('--seed', type=int, default=20261029)
    parser.add_argument('--random-per-split', type=int, default=75)
    parser.add_argument('--candidate-per-split', type=int, default=75)
    parser.add_argument('--test-fraction', type=float, default=.25)
    parser.add_argument('--max-chars', type=int, default=1800)
    parser.add_argument('--context-turns', type=int, default=2)
    parser.add_argument('--double-fraction', type=float, default=.2)
    args = parser.parse_args()
    if not 0 < args.test_fraction < 1 or not 0 <= args.double_fraction <= 1:
        parser.error('Invalid fraction')
    if min(args.random_per_split, args.candidate_per_split, args.context_turns) < 0 or args.max_chars < 100:
        parser.error('Sample sizes/context must be nonnegative; max-chars >= 100')
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error('Output directory must be empty to protect existing annotations')
    audit = {'version': VERSION, 'input_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest(),
             'parameters': {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
             'interviews': [], 'input_error': None}
    rng = random.Random(args.seed)
    pools = {'development': {'random': [], 'candidate': []}, 'test': {'random': [], 'candidate': []}}
    counts = collections.Counter()
    seen_ids = set()
    split_groups = {}
    with (args.output/'interviews.jsonl').open('w', encoding='utf-8') as docs, (args.output/'passages.jsonl').open('w', encoding='utf-8') as passages:
        for index, (record, raw_start, raw_end) in enumerate(read_records(args.input, audit)):
            iid = str(record.get('nid') or f'record-{index}')
            if iid in seen_ids:
                raise ValueError(f'Duplicate interview id: {iid}')
            seen_ids.add(iid)
            text, turns, warnings = parse_transcript(record.get('body', ''))
            for t in turns:
                t['turn_id'] = f'{iid}:t{t["turn_index"]:05d}'
                t['speaker_identity'] = speaker_identity(t['speaker_label'], record)
            group = plain(record.get('field_interviewee_name', '')).casefold().strip() or iid
            # Same interviewee's sessions stay together; stable when corpus order changes.
            bucket = int(digest(f'{args.seed}:{group}')[:16], 16)/16**16
            split = 'test' if bucket < args.test_fraction else 'development'
            split_groups[group] = split
            doc = {'interview_id': iid, 'split': split, 'split_group': group,
                   'source_record_char_start': raw_start, 'source_record_char_end': raw_end,
                   'metadata_raw': {k:v for k,v in record.items() if k != 'body'},
                   'body_html': record.get('body', ''), 'text': text, 'text_sha256': digest(text),
                   'turns': turns, 'parser_warnings': warnings}
            dump_line(docs, doc)
            units = list(segments(turns, args.max_chars))
            for u in units:
                ti = u['turn_index']
                lo, hi = max(0, ti-args.context_turns), min(len(turns), ti+args.context_turns+1)
                # Full focal turn retained even if the focal unit is a long-turn fragment.
                view_start, view_end = turns[lo]['start'], turns[hi-1]['end']
                pid = f'{iid}:p{u["start"]:08d}-{u["end"]:08d}'
                passage = {'passage_id': pid, 'interview_id': iid, 'split': split,
                           'text_sha256': doc['text_sha256'], 'focal': u,
                           'focal_text': text[u['start']:u['end']],
                           'context_start': view_start, 'context_end': view_end,
                           'context_text': text[view_start:view_end], 'turns': turns[lo:hi],
                           'parser_warnings': warnings}
                hit = bool(LEXICAL.search(passage['focal_text']))
                dump_line(passages, {**passage, 'lexical_candidate': hit})
                for stratum, eligible, capacity in [('random', True, args.random_per_split), ('candidate', hit, args.candidate_per_split)]:
                    if not eligible:
                        continue
                    key = (split, stratum)
                    counts[key] += 1
                    pool = pools[split][stratum]
                    # Reservoir sampling bounds memory; random sample includes retrieval negatives.
                    if len(pool) < capacity:
                        pool.append(passage)
                    else:
                        j = rng.randrange(counts[key])
                        if j < capacity:
                            pool[j] = passage
            audit['interviews'].append({'interview_id': iid, 'split': split, 'turns': len(turns),
                                        'passages': len(units), 'warnings': warnings})
    selection = []
    for split, strata in pools.items():
        merged = {}
        for stratum, rows in strata.items():
            for row in rows:
                pid = row['passage_id']
                if pid not in merged:
                    merged[pid] = {**row, 'sampling_strata': []}
                merged[pid]['sampling_strata'].append(stratum)
        selected = list(merged.values())
        rng.shuffle(selected)
        double_ids = {r['passage_id'] for r in rng.sample(selected, round(len(selected)*args.double_fraction))}
        with (args.output/f'{split}_passages.jsonl').open('w', encoding='utf-8') as out:
            for row in selected:
                selection.append({'passage_id': row['passage_id'], 'strata': row['sampling_strata'], 'split': split})
                # Retrieval signals are deliberately absent from the annotator view.
                row.pop('sampling_strata')
                row['annotation'] = {'annotator_id': None, 'status': 'unreviewed',
                    'contribution_present': None, 'notes': '', 'elapsed_seconds': None}
                row['independent_reviews_required'] = 2 if row['passage_id'] in double_ids else 1
                dump_line(out, passage_record(row))
        # No human claims or spans exist at preprocessing time.
        (args.output/f'{split}_claims.jsonl').write_text('', encoding='utf-8')
        (args.output/f'{split}_spans.jsonl').write_text('', encoding='utf-8')
    audit['annotation_layout'] = {'tables': ['passages', 'claims', 'spans'], 'csv_importer': 'scripts/import_annotation_csv.py'}
    audit['sampling'] = {f'{k[0]}:{k[1]}': {'population': n, 'sample_size': len(pools[k[0]][k[1]])} for k,n in counts.items()}
    audit['selection'] = selection
    audit['summary'] = {'complete_interviews': len(seen_ids), 'split_groups': len(split_groups),
                         'selected_passages': len(selection),
                         'warning_counts': dict(collections.Counter(w for i in audit['interviews'] for w in i['warnings']))}
    write_json(args.output/'manifest.json', audit)
    print(json.dumps(audit['summary'], indent=2))
    if audit['input_error']:
        print('WARNING: incomplete input; details in manifest.json')


if __name__ == '__main__':
    main()
