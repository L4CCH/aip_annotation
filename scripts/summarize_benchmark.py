#!/usr/bin/env python3
"""Summarize a prepared benchmark snapshot and publish aggregate-only results."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median

from export_annotation_csv import SPLITS


def jsonl(path):
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def distribution(values):
    return {'mean': mean(values), 'median': median(values)} if values else {
        'mean': None, 'median': None,
    }


def passage_lengths(row):
    return len(row['focal_text']), len(row['context_text'])


def median_passage_lengths(pairs):
    return {
        'median_focal_characters': median(focal for focal, _ in pairs) if pairs else None,
        'median_context_characters': median(context for _, context in pairs) if pairs else None,
    }


def assignment_workload(path, selected):
    reviewers = Counter()
    counts = Counter()
    seen = set()
    with path.open(encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            key = row['split'], row['passage_id']
            names = [row[field].strip().casefold() for field in ('annotator_1', 'annotator_2')]
            if key in seen or key not in selected:
                raise ValueError(f'Duplicate or unexpected assignment: {key}')
            if not all(names) or len(set(names)) != 2:
                raise ValueError(f'Expected two distinct reviewers for {key}')
            seen.add(key)
            counts[row['split']] += 1
            reviewers.update(names)
    if seen != selected:
        raise ValueError(f'Missing assignments for {len(selected - seen)} selected passages')
    return {
        'assigned_passages': len(seen),
        'assigned_passages_by_split': {split: counts[split] for split in SPLITS},
        'assigned_reviews': sum(reviewers.values()),
        'reviewers': len(reviewers),
        'reviews_per_reviewer': dict(sorted(Counter(reviewers.values()).items())),
    }


def summarize(source, assignments, manifest):
    inventory = {row['interview_id']: row for row in manifest['interviews']}
    scopes = ('overall', *SPLITS)
    lengths = {scope: [] for scope in scopes}
    turn_counts = {scope: [] for scope in scopes}
    groups = {scope: set() for scope in scopes}
    counts = {scope: Counter() for scope in scopes}
    warnings = {scope: Counter() for scope in scopes}
    max_chars = manifest['parameters']['max_chars']

    for doc in jsonl(source / 'interviews.jsonl'):
        audited = inventory.pop(doc['interview_id'], None)
        turns = doc['turns']
        split = doc['split']
        if audited is None or (split, len(turns), doc['parser_warnings']) != (
            audited['split'], audited['turns'], audited['warnings']
        ):
            raise ValueError(f'Interview disagrees with manifest: {doc["interview_id"]}')
        roles = Counter(turn['speaker_identity']['role'] for turn in turns)
        subdivided = sum(turn['end'] - turn['start'] > max_chars for turn in turns)
        for scope in ('overall', split):
            groups[scope].add(doc['split_group'])
            lengths[scope].append(len(doc['text']))
            turn_counts[scope].append(len(turns))
            counts[scope].update({
                'turns': len(turns),
                'interviews_with_warnings': bool(doc['parser_warnings']),
                'unknown_speaker_turns': roles['unknown'],
                'unresolved_speaker_turns': roles['unresolved'],
                'subdivided_turns': subdivided,
                'focal_passages': audited['passages'],
            })
            warnings[scope].update(doc['parser_warnings'])
    if inventory or groups['development'] & groups['test']:
        raise ValueError('Incomplete interview inventory or split groups shared across splits')

    corpus = {
        scope: {
            'interviews': len(lengths[scope]),
            'interviewee_groups': len(groups[scope]),
            **dict.fromkeys(('turns', 'interviews_with_warnings', 'unknown_speaker_turns',
                             'unresolved_speaker_turns', 'subdivided_turns', 'focal_passages'), 0),
            **counts[scope],
            'turns_per_interview': distribution(turn_counts[scope]),
            'canonical_transcript_characters': distribution(lengths[scope]),
            'parser_warning_counts': dict(sorted(warnings[scope].items())),
        }
        for scope in scopes
    }

    memberships = {(row['split'], row['passage_id']): set(row['strata'])
                   for row in manifest['selection']}
    sampling = {}
    seen = set()
    pooled = {stratum: [] for stratum in ('random', 'candidate', 'all_selected')}
    for split in SPLITS:
        lengths_by_stratum = {stratum: [] for stratum in pooled}
        overlap = 0
        for row in jsonl(source / f'{split}_passages.jsonl'):
            key = split, row['passage_id']
            if key not in memberships or key in seen or row['split'] != split:
                raise ValueError(f'Selected passage disagrees with manifest: {key}')
            seen.add(key)
            strata = memberships[key]
            if not strata or not strata <= {'random', 'candidate'}:
                raise ValueError(f'Invalid sampling membership: {key}')
            overlap += len(strata) == 2
            lengths_pair = passage_lengths(row)
            for stratum in strata | {'all_selected'}:
                lengths_by_stratum[stratum].append(lengths_pair)
                pooled[stratum].append(lengths_pair)

        sampling[split] = {'overlap': overlap, 'strata': {}}
        for stratum, pairs in lengths_by_stratum.items():
            stats = {
                'selected': len(pairs),
                **median_passage_lengths(pairs),
            }
            if stratum != 'all_selected':
                recorded = manifest['sampling'].get(f'{split}:{stratum}',
                                                    {'population': 0, 'sample_size': 0})
                if recorded['sample_size'] != len(pairs):
                    raise ValueError(f'Sample size disagrees with manifest: {split}/{stratum}')
                stats['population'] = recorded['population']
                stats['exclusive_selected'] = len(pairs) - overlap
            sampling[split]['strata'][stratum] = stats
        if sampling[split]['strata']['random']['population'] != corpus[split]['focal_passages']:
            raise ValueError(f'Passage population disagrees with manifest: {split}')

    if seen != memberships.keys() or len(seen) != len(manifest['selection']):
        raise ValueError('Selection is incomplete or the manifest contains duplicate passages')
    workload = assignment_workload(assignments, seen)
    population_lengths = []
    population_counts = Counter()
    for row in jsonl(source / 'passages.jsonl'):
        population_lengths.append(passage_lengths(row))
        population_counts[row['split']] += 1
    expected_counts = Counter({split: corpus[split]['focal_passages'] for split in SPLITS})
    if population_counts != expected_counts:
        raise ValueError('Full passage inventory counts disagree with the manifest')

    return {
        'input_sha256': manifest['input_sha256'],
        'corpus': corpus,
        'pooled_passage_lengths': {
            group: {'passages': len(pairs), **median_passage_lengths(pairs)}
            for group, pairs in {'full_population': population_lengths, **pooled}.items()
        },
        'sampling': sampling,
        'assignment_workload': workload,
    }


def markdown(stats):
    def cell(value):
        if value is None:
            return '—'
        if isinstance(value, float):
            return f'{value:,.2f}'.rstrip('0').rstrip('.')
        return f'{value:,}' if isinstance(value, int) else str(value)

    def table(headers, rows):
        return ['| ' + ' | '.join(headers) + ' |',
                '| ' + ' | '.join('---' for _ in headers) + ' |',
                *('| ' + ' | '.join(map(cell, row)) + ' |' for row in rows), '']

    lines = ['# Corpus statistics', '',
             f'Original export SHA-256 `{stats["input_sha256"]}`.', '',
             'Lengths use Python Unicode characters. Context length includes the focal text. '
             'A turn was subdivided if it exceeded the preparation character limit. '
             'Sampling memberships count toward both strata when they overlap.', '',
             '## Transcript preprocessing, passage construction, and partitioning', '']
    corpus = stats['corpus']
    rows = []
    for key, value in corpus['overall'].items():
        label = key.replace('_', ' ').capitalize()
        if isinstance(value, dict):
            rows.extend([f'{label} ({metric.replace("_", " ")})',
                         *(scope[key].get(metric, 0) for scope in corpus.values())]
                        for metric in value)
        else:
            rows.append([label, *(scope[key] for scope in corpus.values())])
    lines.extend(table(['Statistic', 'Overall', 'Development', 'Test'], rows))

    lines.extend(['## Table 7. Pooled passage lengths', ''])
    labels = {
        'full_population': 'Full population',
        'random': 'Random sample',
        'candidate': 'Lexical sample',
        'all_selected': 'Combined sample',
    }
    lines.extend(table(['Passage group', 'Passages', 'Median focal characters',
                        'Median context characters'],
                       [(labels[group], values['passages'], values['median_focal_characters'],
                         values['median_context_characters'])
                        for group, values in stats['pooled_passage_lengths'].items()]))

    lines.extend(['## Passage sampling', ''])
    rows = []
    for split, sampling in stats['sampling'].items():
        for stratum, values in sampling['strata'].items():
            rows.append([split, stratum.replace('_', ' '), values.get('population'),
                         values['selected'], values.get('exclusive_selected'),
                         values['median_focal_characters'], values['median_context_characters']])
    lines.extend(table(['Split', 'Stratum', 'Population', 'Selected', 'Exclusive selections',
                        'Median focal characters', 'Median context characters'], rows))
    lines.extend(table(['Split', 'Selected by both strata'],
                       [(split, values['overlap']) for split, values in stats['sampling'].items()]))

    workload = stats['assignment_workload']
    lines.extend(['## Annotation workload', ''])
    lines.extend(table(['Statistic', 'Count'], [
        ('Assigned passages', workload['assigned_passages']),
        *((f'{split.capitalize()} assigned passages', count)
          for split, count in workload['assigned_passages_by_split'].items()),
        ('Assigned reviews', workload['assigned_reviews']),
        ('Reviewers', workload['reviewers']),
    ]))
    lines.extend(table(['Assigned reviews per reviewer', 'Reviewers'],
                       workload['reviews_per_reviewer'].items()))
    return '\n'.join(lines)


def preparation_summary(manifest, stats):
    # Allowlist public parameters and parser diagnostics. Exclude paths and all row-level data.
    parameter_names = ('seed', 'random_per_split', 'candidate_per_split', 'test_fraction',
                       'max_chars', 'context_turns', 'double_fraction')
    error = manifest['input_error']
    if error is not None:
        error = {key: error[key] for key in (
            'reason', 'record_index', 'record_start_char', 'unparsed_characters', 'char_offset'
        ) if key in error}
    return {
        'version': manifest['version'],
        'input_sha256': manifest['input_sha256'],
        'parameters': {key: manifest['parameters'][key] for key in parameter_names
                       if key in manifest['parameters']},
        'input_error': error,
        'corpus': {scope: {key: values[key] for key in ('interviews', 'interviewee_groups',
                                                       'turns', 'focal_passages',
                                                       'interviews_with_warnings',
                                                       'parser_warning_counts')}
                   for scope, values in stats['corpus'].items()},
        'sampling': manifest['sampling'],
        'selected_passages': stats['assignment_workload']['assigned_passages'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('annotation_data'))
    parser.add_argument('--assignments', type=Path, default=Path('ANNOTATION_ASSIGNMENTS.csv'))
    parser.add_argument('--output', type=Path, default=Path('results'))
    args = parser.parse_args()
    manifest = json.loads((args.source / 'manifest.json').read_text(encoding='utf-8'))
    stats = summarize(args.source, args.assignments, manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    for filename, data in [('corpus_statistics.json', stats),
                           ('preparation_summary.json', preparation_summary(manifest, stats))]:
        (args.output / filename).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    (args.output / 'corpus_statistics.md').write_text(markdown(stats), encoding='utf-8')


if __name__ == '__main__':
    main()
