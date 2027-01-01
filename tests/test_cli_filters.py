import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from receipt_parser import main


class FailedOnlyCliTest(unittest.TestCase):
    def test_empty_failed_selection(self):
        payload = {'receipts': [
            {'transactionHash': '0xabc', 'status': '0x1', 'gasUsed': '0x10', 'logs': []},
            {'transactionHash': '0xdef', 'status': '0x1', 'gasUsed': '0x20', 'logs': []},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'receipts.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue().splitlines(), ['failed_receipts=0 gas=0 logs=0'])


if __name__ == '__main__':
    unittest.main()
