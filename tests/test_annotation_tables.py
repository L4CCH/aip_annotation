import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from export_annotation_csv import export, write_jsonl, read_jsonl
from import_annotation_csv import import_csv


class AnnotationTableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root/'source'
        self.source.mkdir()
        import hashlib
        text = 'Alice built the detector.'
        interviews = []
        for split in ('development', 'test'):
            tid = f'{split}:t0'
            turn = {'turn_id': tid, 'start': 0, 'end': len(text), 'text': text, 'speaker_label': 'Bob'}
            row = {'passage_id': split+':p0', 'interview_id': split, 'split': split,
                   'text_sha256': hashlib.sha256(text.encode()).hexdigest(),
                   'focal_start': 0, 'focal_end': len(text), 'focal_text': text,
                   'context_start': 0, 'context_end': len(text), 'context_text': text,
                   'conversation': 'Bob:\n'+text, 'turns': [turn], 'focal_turn_index': 0,
                   'parser_warnings': '', 'independent_reviews_required': 1,
                   'annotator_id': None, 'status': 'unreviewed', 'contribution_present': None,
                   'notes': '', 'elapsed_seconds': None}
            write_jsonl(self.source/f'{split}_passages.jsonl', [row])
            for table in ('claims', 'spans'):
                write_jsonl(self.source/f'{split}_{table}.jsonl', [])
            interviews.append({'interview_id': split, 'text': text, 'turns': [turn]})
        write_jsonl(self.source/'interviews.jsonl', interviews)
        self.csv = self.root/'csv'
        export(self.source, self.csv)

    def edit(self, table, changes):
        path = self.csv/f'development_{table}.csv'
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            rows = list(reader)
        rows[0].update(changes)
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def positive(self):
        self.edit('passages', {'annotator_id': 'a1', 'status': 'complete', 'contribution_present': 'true'})
        self.edit('claims', {'annotator_id': 'a1', 'claim_id': 'c1',
            'contributor_reference_status': 'named_individual', 'contributor_name': 'Alice',
            'contribution_description': 'Built detector', 'contribution_type': 'technical',
            'explicitness': 'explicit_contribution', 'speaker_turn_ids': 'development:t0',
            'self_vs_other': 'other', 'context_requirement': 'sentence_local', 'interviewee_assertion': 'true'})
        self.edit('spans', {'annotator_id': 'a1', 'claim_id': 'c1', 'span_id': 's1',
            'span_type': 'evidence', 'start': '0', 'end': '25', 'text': 'Alice built the detector.'})

    def test_blank_roundtrip_has_no_claims_or_spans(self):
        out = self.root/'out'
        import_csv(self.source, self.csv, out)
        for table in ('claims', 'spans'):
            self.assertEqual(read_jsonl(out/f'development_{table}.jsonl'), [])
        self.assertIsNone(read_jsonl(out/'development_passages.jsonl')[0]['contribution_present'])

    def test_positive_and_multiple_claims_roundtrip(self):
        self.positive()
        # A second distinct claim and its span on the same passage test one-to-many links.
        for table, id_field, new_id in [('claims','claim_id','c2'),('spans','span_id','s2')]:
            path = self.csv/f'development_{table}.csv'
            with path.open(encoding='utf-8-sig',newline='') as f:
                reader = csv.DictReader(f); fields=reader.fieldnames; row=list(reader)[0]
            row['claim_id']='c2'; row[id_field]=new_id
            with path.open('a',encoding='utf-8',newline='') as f:
                csv.DictWriter(f,fieldnames=fields).writerow(row)
        out=self.root/'out'
        import_csv(self.source,self.csv,out)
        self.assertEqual(len(read_jsonl(out/'development_claims.jsonl')),2)
        self.assertEqual(len(read_jsonl(out/'development_spans.jsonl')),2)
        export(out,self.root/'reexport')

    def test_legacy_review_count_with_updated_packet(self):
        self.positive()
        path = self.source/'development_passages.jsonl'
        rows = read_jsonl(path)
        rows[0]['independent_reviews_required'] = 2
        write_jsonl(path, rows)
        out = self.root/'out'
        import_csv(self.source, self.csv, out)
        row = read_jsonl(out/'development_passages.jsonl')[0]
        self.assertEqual(row['independent_reviews_required'], 2)
        self.assertTrue(row['contribution_present'])
        self.assertEqual(len(read_jsonl(out/'development_claims.jsonl')), 1)

    def test_invalid_span_rejected_without_output(self):
        self.positive()
        self.edit('spans', {'end': '24'})
        with self.assertRaisesRegex(ValueError,'coordinates'):
            import_csv(self.source,self.csv,self.root/'out')
        self.assertFalse((self.root/'out').exists())

    def test_source_text_edit_rejected(self):
        self.edit('passages', {'focal_text':'changed'})
        with self.assertRaisesRegex(ValueError,'Protected'):
            import_csv(self.source,self.csv,self.root/'out')

    def test_negative_with_claim_rejected(self):
        self.positive()
        self.edit('passages',{'contribution_present':'false'})
        with self.assertRaisesRegex(ValueError,'positive passage'):
            import_csv(self.source,self.csv,self.root/'out')

    def test_unknown_label_rejected(self):
        self.edit('claims',{'explicitness':'made_up'})
        with self.assertRaisesRegex(ValueError,'invalid explicitness'):
            import_csv(self.source,self.csv,self.root/'out')

    def test_export_never_overwrites_csv(self):
        with self.assertRaises(FileExistsError):
            export(self.source,self.csv)


if __name__ == '__main__':
    unittest.main()
