'''Parse transaction receipt exports into compact summaries.'''

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence


class ReceiptError(ValueError):
    '''Raised when receipt input cannot be interpreted.'''


@dataclass(frozen=True)
class ReceiptSummary:
    '''Compact view of a transaction receipt.'''

    tx_hash: str
    status: str
    gas_used: int
    log_count: int
    block_number: int | None


def _quantity(value: Any, field: str) -> int:
    '''Convert a decimal or 0x-prefixed quantity to a non-negative integer.'''

    if isinstance(value, bool):
        raise ReceiptError(f'{field} must be a quantity')
    if isinstance(value, int):
        if value < 0:
            raise ReceiptError(f'{field} must not be negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ReceiptError(f'{field} must not be empty')
        try:
            parsed = int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f'{field} is not a valid quantity: {value!r}') from exc
        if parsed < 0:
            raise ReceiptError(f'{field} must not be negative')
        return parsed
    raise ReceiptError(f'{field} must be a string or integer')


def parse_gas_used(value: Any) -> int:
    '''Return gas used as an integer.'''

    return _quantity(value, 'gasUsed')


def parse_block_number(value: Any) -> int | None:
    '''Return a block number when present.'''

    if value is None:
        return None
    return _quantity(value, 'blockNumber')


def parse_status(value: Any) -> str:
    '''Normalize common receipt status encodings.'''

    if isinstance(value, bool):
        return 'success' if value else 'failed'
    if isinstance(value, int):
        if value == 1:
            return 'success'
        if value == 0:
            return 'failed'
        return 'unknown'
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {'0x1', '1', 'success', 'true'}:
            return 'success'
        if normalized in {'0x0', '0', 'failed', 'false'}:
            return 'failed'
    return 'unknown'


def normalize_receipts(payload: Any) -> list[dict[str, Any]]:
    '''Accept a bare array, a wrapped array, or a single receipt object.'''

    if isinstance(payload, list):
        receipts = payload
    elif isinstance(payload, dict):
        wrapped = payload.get('receipts')
        if isinstance(wrapped, list):
            receipts = wrapped
        elif 'transactionHash' in payload or 'gasUsed' in payload:
            receipts = [payload]
        else:
            raise ReceiptError('object must contain a receipts array or receipt fields')
    else:
        raise ReceiptError('receipt payload must be an object or array')

    for index, item in enumerate(receipts):
        if not isinstance(item, dict):
            raise ReceiptError(f'receipt {index} is not an object')
    return receipts


def _tx_hash(receipt: dict[str, Any], index: int) -> str:
    value = receipt.get('transactionHash') or receipt.get('txHash') or receipt.get('hash')
    if isinstance(value, str) and value.strip():
        return value.strip()
    return f'receipt-{index}'


def _log_count(receipt: dict[str, Any]) -> int:
    logs = receipt.get('logs', [])
    if logs is None:
        return 0
    if not isinstance(logs, list):
        raise ReceiptError('logs must be an array')
    return len(logs)


def summarize_receipt(receipt: dict[str, Any], index: int = 0) -> ReceiptSummary:
    '''Build one summary from a receipt mapping.'''

    if not isinstance(receipt, dict):
        raise ReceiptError(f'receipt {index} is not an object')
    return ReceiptSummary(
        tx_hash=_tx_hash(receipt, index),
        status=parse_status(receipt.get('status')),
        gas_used=parse_gas_used(receipt.get('gasUsed', 0)),
        log_count=_log_count(receipt),
        block_number=parse_block_number(receipt.get('blockNumber')),
    )


def summarize_receipts(receipts: Iterable[dict[str, Any]]) -> list[ReceiptSummary]:
    '''Summarize every receipt in order.'''

    return [summarize_receipt(receipt, index) for index, receipt in enumerate(receipts)]


def parse_receipts(payload: Any) -> list[ReceiptSummary]:
    '''Normalize and summarize a receipt payload.'''

    return summarize_receipts(normalize_receipts(payload))


def failed_receipts(summaries: Sequence[ReceiptSummary]) -> list[ReceiptSummary]:
    '''Return only summaries whose normalized status is failed.'''

    return [item for item in summaries if item.status == 'failed']


def total_gas(summaries: Iterable[ReceiptSummary]) -> int:
    '''Return the sum of gas used across summaries.'''

    return sum(item.gas_used for item in summaries)


def format_table(summaries: Sequence[ReceiptSummary]) -> str:
    '''Render summaries as a compact aligned table.'''

    headers = ('TX', 'STATUS', 'GAS', 'LOGS', 'BLOCK')
    rows = [headers]
    for item in summaries:
        rows.append(
            (
                item.tx_hash,
                item.status,
                str(item.gas_used),
                str(item.log_count),
                '' if item.block_number is None else str(item.block_number),
            )
        )
    widths = [max(len(row[column]) for row in rows) for column in range(len(headers))]
    lines = []
    for row in rows:
        line = '  '.join(cell.ljust(widths[column]) for column, cell in enumerate(row))
        lines.append(line.rstrip())
    return '\n'.join(lines)


def format_json(summaries: Sequence[ReceiptSummary]) -> str:
    '''Render summaries as indented JSON.'''

    return json.dumps([asdict(item) for item in summaries], indent=2, sort_keys=True)


def load_receipts(path: str | Path) -> list[ReceiptSummary]:
    '''Read and parse a receipt JSON file.'''

    source = Path(path)
    try:
        text = source.read_text(encoding='utf-8')
    except OSError as exc:
        raise ReceiptError(f'cannot read {source}: {exc}') from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReceiptError(f'invalid JSON in {source}: {exc.msg}') from exc
    return parse_receipts(payload)
