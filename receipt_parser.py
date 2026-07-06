'''Parse Ethereum-style transaction receipts from JSON.'''

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


class ReceiptError(ValueError):
    '''Raised when receipt JSON does not match the expected shape.'''


def _parse_quantity(value: Any, field: str, index: int) -> int:
    if isinstance(value, bool):
        raise ReceiptError(f'receipt {index}: {field} must be an integer or hex quantity')
    if isinstance(value, int):
        if value < 0:
            raise ReceiptError(f'receipt {index}: {field} cannot be negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ReceiptError(f'receipt {index}: {field} is empty')
        try:
            parsed = int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f'receipt {index}: {field} is not a quantity') from exc
        if parsed < 0:
            raise ReceiptError(f'receipt {index}: {field} cannot be negative')
        return parsed
    raise ReceiptError(f'receipt {index}: {field} must be an integer or hex quantity')


def _parse_status(value: Any, index: int) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {'success', 'true'}:
            return True
        if text in {'failed', 'false'}:
            return False
        try:
            number = int(text, 16) if text.startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f'receipt {index}: status is not recognized') from exc
        return number != 0
    raise ReceiptError(f'receipt {index}: status is not recognized')


@dataclass(frozen=True)
class Receipt:
    transaction_hash: str
    gas_used: int
    log_count: int
    successful: bool

    @property
    def failed(self) -> bool:
        return not self.successful

    @classmethod
    def from_mapping(cls, raw: Any, index: int) -> 'Receipt':
        if not isinstance(raw, dict):
            raise ReceiptError(f'receipt {index}: expected an object')
        tx_hash = raw.get('transactionHash', raw.get('transaction_hash'))
        if not isinstance(tx_hash, str) or not tx_hash.strip():
            raise ReceiptError(f'receipt {index}: transactionHash is required')
        gas_used = _parse_quantity(raw.get('gasUsed', raw.get('gas_used')), 'gasUsed', index)
        logs = raw.get('logs', [])
        if not isinstance(logs, list):
            raise ReceiptError(f'receipt {index}: logs must be a list')
        successful = _parse_status(raw.get('status'), index)
        return cls(tx_hash.strip(), gas_used, len(logs), successful)

    def format_line(self) -> str:
        state = 'ok' if self.successful else 'failed'
        if len(self.transaction_hash) <= 18:
            short_hash = self.transaction_hash
        else:
            short_hash = f'{self.transaction_hash[:10]}...{self.transaction_hash[-6:]}'
        return f'{short_hash} status={state} gas={self.gas_used} logs={self.log_count}'


def parse_receipts(payload: Any) -> list[Receipt]:
    if isinstance(payload, dict) and 'receipts' in payload:
        items = payload['receipts']
    elif isinstance(payload, list):
        items = payload
    else:
        raise ReceiptError('expected a receipt list or an object with a receipts list')
    if not isinstance(items, list):
        raise ReceiptError('receipts must be a list')
    return [Receipt.from_mapping(item, index) for index, item in enumerate(items, start=1)]


def load_receipts(path: Path) -> list[Receipt]:
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except OSError as exc:
        raise ReceiptError(f'cannot read {path}: {exc}') from exc
    except json.JSONDecodeError as exc:
        raise ReceiptError(f'invalid JSON in {path}: {exc}') from exc
    return parse_receipts(payload)


def format_summary(receipts: Sequence[Receipt], failed_only: bool) -> str:
    selected = [receipt for receipt in receipts if receipt.failed] if failed_only else list(receipts)
    gas = sum(receipt.gas_used for receipt in selected)
    logs = sum(receipt.log_count for receipt in selected)
    if failed_only:
        return f'failed_receipts={len(selected)} gas={gas} logs={logs}'
    failed = sum(1 for receipt in receipts if receipt.failed)
    return f'receipts={len(receipts)} total_gas={gas} failed={failed} logs={logs}'


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog='receipt', description='Report gas and log counts from transaction receipts.')
    parser.add_argument('receipts', type=Path, help='JSON file with a receipts array')
    parser.add_argument('--failed-only', action='store_true', help='print only failed receipts')
    args = parser.parse_args(argv)
    try:
        receipts = load_receipts(args.receipts)
    except ReceiptError as exc:
        parser.exit(1, f'receipt: {exc}')
    selected = [receipt for receipt in receipts if receipt.failed] if args.failed_only else receipts
    for receipt in selected:
        print(receipt.format_line())
    print(format_summary(receipts, args.failed_only))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
