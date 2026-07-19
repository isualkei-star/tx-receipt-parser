import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from receipt_parser import Receipt, ReceiptError, format_summary, main, parse_receipts


def sample_payload():
    return [
        {'transactionHash': '0xabc', 'status': '0x1', 'gasUsed': '0x5208', 'logs': []},
        {'transactionHash': '0xdef', 'status': '0x0', 'gasUsed': '0x1d4c0', 'logs': [{'address': '0x1'}, {'address': '0x2'}]},
    ]


class ParseReceiptsTest(unittest.TestCase):
    def test_parses_list_and_hex_quantities(self):
        receipts = parse_receipts(sample_payload())
        self.assertEqual(len(receipts), 2)
        self.assertEqual(receipts[0].gas_used, 21000)
        self.assertFalse(receipts[0].failed)
        self.assertTrue(receipts[1].failed)
        self.assertEqual(receipts[1].log_count, 2)

    def test_accepts_receipts_object(self):
        receipts = parse_receipts({'receipts': sample_payload()})
        self.assertEqual([receipt.transaction_hash for receipt in receipts], ['0xabc', '0xdef'])

    def test_accepts_decimal_and_named_status(self):
        receipts = parse_receipts([
            {'transactionHash': '0x1', 'status': 'success', 'gasUsed': 1},
            {'transactionHash': '0x2', 'status': 'failed', 'gasUsed': '2'},
        ])
        self.assertTrue(receipts[0].successful)
        self.assertTrue(receipts[1].failed)

    def test_rejects_missing_hash(self):
        with self.assertRaises(ReceiptError):
            parse_receipts([{'status': '0x1', 'gasUsed': '0x1'}])

    def test_rejects_bad_gas(self):
        with self.assertRaises(ReceiptError):
            parse_receipts([{'transactionHash': '0x1', 'status': '0x1', 'gasUsed': 'nope'}])

    def test_rejects_bad_logs(self):
        with self.assertRaises(ReceiptError):
            parse_receipts([{'transactionHash': '0x1', 'status': '0x1', 'gasUsed': '0x1', 'logs': {}}])


class SummaryTest(unittest.TestCase):
    def test_all_receipts_summary(self):
        receipts = parse_receipts(sample_payload())
        self.assertEqual(format_summary(receipts, False), 'receipts=2 total_gas=141000 failed=1 logs=2')

    def test_failed_only_summary(self):
        receipts = parse_receipts(sample_payload())
        self.assertEqual(format_summary(receipts, True), 'failed_receipts=1 gas=120000 logs=2')


class CliTest(unittest.TestCase):
    def test_cli_filters_failed_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'receipts.json'
            path.write_text(json.dumps({'receipts': sample_payload()}), encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn('status=failed', lines[0])
        self.assertEqual(lines[1], 'failed_receipts=1 gas=120000 logs=2')

    def test_cli_reports_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.json'
            path.write_text('{', encoding='utf-8')
            with self.assertRaises(SystemExit) as raised:
                main([str(path)])
        self.assertEqual(raised.exception.code, 1)


if __name__ == '__main__':
    unittest.main()
