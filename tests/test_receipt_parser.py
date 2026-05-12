'''Tests for receipt parsing and formatting.'''

import json
import tempfile
import unittest
from pathlib import Path

from src.receipt_parser import (
    ReceiptError,
    failed_receipts,
    format_table,
    load_receipts,
    normalize_receipts,
    parse_block_number,
    parse_gas_used,
    parse_receipts,
    parse_status,
    summarize_receipt,
    total_gas,
)


class QuantityTests(unittest.TestCase):
    def test_parse_hex_gas(self):
        self.assertEqual(parse_gas_used('0x5208'), 21000)

    def test_parse_decimal_gas(self):
        self.assertEqual(parse_gas_used('21000'), 21000)

    def test_parse_integer_gas(self):
        self.assertEqual(parse_gas_used(21000), 21000)

    def test_negative_gas_is_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_gas_used(-1)

    def test_block_number_can_be_absent(self):
        self.assertIsNone(parse_block_number(None))
        self.assertEqual(parse_block_number('0x10'), 16)


class StatusTests(unittest.TestCase):
    def test_status_variants(self):
        self.assertEqual(parse_status('0x1'), 'success')
        self.assertEqual(parse_status('0x0'), 'failed')
        self.assertEqual(parse_status(True), 'success')
        self.assertEqual(parse_status(False), 'failed')
        self.assertEqual(parse_status('weird'), 'unknown')


class NormalizeTests(unittest.TestCase):
    def test_bare_array(self):
        payload = [{'transactionHash': '0xabc', 'gasUsed': 1}]
        self.assertEqual(normalize_receipts(payload), payload)

    def test_wrapped_array(self):
        payload = {'receipts': [{'transactionHash': '0xabc', 'gasUsed': 1}]}
        self.assertEqual(normalize_receipts(payload), payload['receipts'])

    def test_single_receipt_object(self):
        payload = {'transactionHash': '0xabc', 'gasUsed': 1}
        self.assertEqual(normalize_receipts(payload), [payload])

    def test_non_object_receipt_is_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_receipts(['not a receipt'])


class SummaryTests(unittest.TestCase):
    def test_summarize_receipt(self):
        receipt = {
            'transactionHash': '0xabc',
            'status': '0x1',
            'gasUsed': '0x5208',
            'logs': [{'index': 0}, {'index': 1}],
            'blockNumber': '0x10',
        }
        summary = summarize_receipt(receipt)
        self.assertEqual(summary.tx_hash, '0xabc')
        self.assertEqual(summary.status, 'success')
        self.assertEqual(summary.gas_used, 21000)
        self.assertEqual(summary.log_count, 2)
        self.assertEqual(summary.block_number, 16)

    def test_missing_hash_gets_fallback(self):
        summary = summarize_receipt({'gasUsed': 1}, index=4)
        self.assertEqual(summary.tx_hash, 'receipt-4')

    def test_failed_filter_and_total(self):
        summaries = parse_receipts(
            [
                {'transactionHash': '0x1', 'status': '0x1', 'gasUsed': 10},
                {'transactionHash': '0x2', 'status': '0x0', 'gasUsed': 20},
            ]
        )
        self.assertEqual([item.tx_hash for item in failed_receipts(summaries)], ['0x2'])
        self.assertEqual(total_gas(summaries), 30)

    def test_table_contains_header_and_values(self):
        summaries = parse_receipts([{'transactionHash': '0x1', 'status': '0x1', 'gasUsed': 10}])
        table = format_table(summaries)
        self.assertIn('TX', table)
        self.assertIn('0x1', table)
        self.assertIn('success', table)

    def test_load_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'receipts.json'
            path.write_text(json.dumps([{'transactionHash': '0x1', 'gasUsed': 1}]), encoding='utf-8')
            self.assertEqual(load_receipts(path)[0].tx_hash, '0x1')


if __name__ == '__main__':
    unittest.main()
