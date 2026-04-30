'''Command line entry point for receipt summaries.'''

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from src.receipt_parser import (
    ReceiptError,
    failed_receipts,
    format_json,
    format_table,
    load_receipts,
)


def build_parser() -> argparse.ArgumentParser:
    '''Create the command line parser.'''

    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Summarize transaction receipt JSON.',
    )
    parser.add_argument('receipts', help='path to a receipt JSON file')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='show only receipts whose status is failed',
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='emit JSON instead of a table',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    '''Run the CLI and return a process exit code.'''

    args = build_parser().parse_args(argv)
    try:
        summaries = load_receipts(args.receipts)
    except ReceiptError as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2

    if args.failed_only:
        summaries = failed_receipts(summaries)

    if args.json:
        print(format_json(summaries))
    elif summaries:
        print(format_table(summaries))
    else:
        print('no receipts matched')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
