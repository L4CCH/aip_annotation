import importlib.util
import unittest

spec = importlib.util.spec_from_file_location('prepare', 'scripts/prepare_annotations.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class PreprocessingTests(unittest.TestCase):
    def test_turns_inline_markup_and_unicode_offsets(self):
        text, turns, warnings = m.parse_transcript('<h3>A:</h3><p>I built <em>café</em> tools.</p><p>Next.</p><h3>B:</h3><p>Who?</p>')
        self.assertEqual(text, 'I built café tools.\n\nNext.\n\nWho?')
        self.assertEqual([t['speaker_label'] for t in turns], ['A', 'B'])
        for t in turns:
            self.assertEqual(text[t['start']:t['end']], t['text'])
        self.assertEqual(warnings, [])

    def test_unlabeled_notes_and_section_headings(self):
        text, turns, warnings = m.parse_transcript('<p>Notes.</p><h3>Session Two</h3><p>More notes.</p>')
        self.assertIn('Notes.', text)
        self.assertIn('Session Two', text)
        self.assertTrue(all(t['speaker_label'] is None for t in turns))
        self.assertIn('no_speaker_labels', warnings)

    def test_fragment_partition_preserves_all_text(self):
        text, turns, _ = m.parse_transcript('<h3>A:</h3><p>'+('word '*1000)+'</p>')
        units = list(m.segments(turns, 100))
        self.assertEqual(''.join(text[u['start']:u['end']] for u in units), text)
        self.assertTrue(all(u['end']-u['start'] <= 100 for u in units))

    def test_ambiguous_surname_is_not_resolved(self):
        self.assertEqual(m.speaker_identity('Smith', {'field_interviewer':'John Smith', 'field_interviewee_name':'Smith, Jane'})['role'], 'unresolved')


if __name__ == '__main__':
    unittest.main()
