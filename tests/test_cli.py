'''Tests for the receipt command line interface.'''

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.cli import main


class CliTests(unittest.TestCase):
    def _write_payload(self, payload):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'receipts.json'
        path.write_text(json.dumps(payload), encoding='utf-8')
        return path

    def test_failed_only_output(self):
        path = self._write_payload(
            [
                {'transactionHash': '0xabc', 'status': '0x1', 'gasUsed': 10},
                {'transactionHash': '0xdef', 'status': '0x0', 'gasUsed': 20},
            ]
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertIn('0xdef', output.getvalue())
        self.assertNotIn('0xabc', output.getvalue())

    def test_json_output(self):
        path = self._write_payload(
            {'receipts': [{'transactionHash': '0xabc', 'status': '0x1', 'gasUsed': 10}]}
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main([str(path), '--json'])
        self.assertEqual(code, 0)
        self.assertIn('0xabc', output.getvalue())

    def test_unknown_status_is_not_failed(self):
        path = self._write_payload(
            [{'transactionHash': '0xabc', 'status': '0x2', 'gasUsed': 10}]
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertIn('no receipts matched', output.getvalue())

    def test_bad_file_returns_two(self):
        output = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = main(['missing.json'])
        self.assertEqual(code, 2)
        self.assertIn('cannot read', errors.getvalue())


if __name__ == '__main__':
    unittest.main()
