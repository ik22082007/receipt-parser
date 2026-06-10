# receipt-parser

Parse Ethereum-style transaction receipt JSON and print gas used, status, block number, and log counts. The CLI is read-only and works on exported files.

## Quick start

```sh
git clone https://github.com/ik22082007/receipt-parser.git
cd receipt-parser
python -m src.cli receipts.json --failed-only
```

Sample input:

```json
[
  {"transactionHash":"0xabc","status":"0x1","gasUsed":"0x5208","logs":[{"index":0}],"blockNumber":"0x10"},
  {"transactionHash":"0xdef","status":"0x0","gasUsed":21000,"logs":[],"blockNumber":17}
]
```

Sample output:

```text
TX     STATUS   GAS    LOGS  BLOCK
0xdef  failed   21000  0     17
```

## Flags

| Flag | Default | Description |
| --- | --- | --- |
| `receipts` | required | Path to a JSON array or an object with a `receipts` array. |
| `--failed-only` | off | Show only receipts whose status is failed. |
| `--json` | off | Emit a JSON array instead of the table. |
| `--help` | n/a | Print usage and exit. |

## Output and exit codes

- Table output is tab-separated with a header row.
- `--json` preserves transaction hash, status, gas used, log count, and block number.
- Exit `0` means parsing succeeded, even when zero receipts match.
- Exit `2` means the file is missing, unreadable, or not valid receipt JSON.
- Hex quantities such as `0x5208` are converted to integers; decimal values are accepted.

## Behavior notes

- A bare array, a single receipt object, and an object with a `receipts` array are accepted.
- Missing transaction hashes are labeled `receipt-<index>` so rows stay traceable.
- A receipt without `logs` reports a log count of zero.
- Status values `0x1`, `1`, `success`, and `true` map to success; `0x0`, `0`, `failed`, and `false` map to failed.
- Any other status value is reported as `unknown` and is not selected by `--failed-only`.

## Tests

```sh
python -m unittest discover -s tests -v
```

The tests use only the Python standard library and temporary files.
