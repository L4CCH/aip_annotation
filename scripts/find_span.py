#!/usr/bin/env python3
"""Find exact quotations in a passage's interview without changing annotation files."""
import argparse
import json
from pathlib import Path

"""
Example:
python3 scripts/find_span.py --passage-id 404511:p00055740-00056720
"""


def find_matches(text, quotation, start=0, end=None):
    """Yield all matching full-transcript ranges, including overlapping matches."""
    if not quotation:
        raise ValueError('Quotation must not be empty.')
    end = len(text) if end is None else end
    position = text.find(quotation, start, end)
    while position != -1:
        yield position, position + len(quotation)
        position = text.find(quotation, position + 1, end)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--passage-id', required=True)
    parser.add_argument('--source', type=Path, default=Path('annotation_data'))
    quotes = parser.add_mutually_exclusive_group()
    quotes.add_argument('--quote', help='Exact quotation; otherwise you will be prompted.')
    quotes.add_argument('--quote-file', type=Path, help='UTF-8 file containing exact quotation, including any newlines.')
    parser.add_argument('--whole-interview', action='store_true', help='Search beyond the displayed passage context.')
    args = parser.parse_args()

    try:
        passage = None
        for split in ('development', 'test'):
            with (args.source / f'{split}_passages.jsonl').open(encoding='utf-8') as handle:
                for line in handle:
                    row = json.loads(line)
                    if row['passage_id'] == args.passage_id:
                        passage = row
                        break
            if passage is not None:
                break
        if passage is None:
            raise ValueError('Passage ID not found in selected development/test passages.')

        interview = None
        with (args.source / 'interviews.jsonl').open(encoding='utf-8') as handle:
            for line in handle:
                row = json.loads(line)
                if row['interview_id'] == passage['interview_id']:
                    interview = row
                    break
        if interview is None:
            raise ValueError('Source interview not found.')

        quotation = (args.quote_file.read_text(encoding='utf-8') if args.quote_file
                     else args.quote if args.quote is not None
                     else input('Paste the exact quotation (without surrounding quotation marks):\n'))
        text = interview['text']
        start, end = ((0, len(text)) if args.whole_interview
                      else (passage['context_start'], passage['context_end']))
        matches = list(find_matches(text, quotation, start, end))
        if not matches:
            raise ValueError('No exact match. Check spaces, punctuation, curly quotes, and line breaks. '
                             'Use --whole-interview if the quotation is outside the displayed context. '
                             'A --quote-file is read exactly, including any trailing newline.')

        print(f'Found {len(matches)} exact match(es). Positions refer to the full canonical transcript.')
        if len(matches) > 1:
            print('Choose the occurrence supporting your claim using the turn IDs and nearby text.')
        for number, (a, b) in enumerate(matches, 1):
            turns = [t['turn_id'] for t in interview['turns'] if t['start'] < b and a < t['end']]
            print(f'\nMatch {number}:')
            print(json.dumps({'start': a, 'end': b, 'text': text[a:b]}, ensure_ascii=False, indent=2))
            print('Turn IDs: ' + '; '.join(turns))
            print('Nearby text: ' + json.dumps(text[max(0, a-80):min(len(text), b+80)], ensure_ascii=False))
        print('\nCopy the chosen start, end, and exact text into your spans CSV. No files were changed.')
    except (OSError, ValueError, EOFError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
