# tx-receipt-parser

Inspect Ethereum-style transaction receipts without a node client. The parser reads a JSON export, normalizes hex quantities, and reports gas used plus log counts.

```sh
python receipt_parser.py samples/receipts.json --failed-only
```

```text
0x8f4c...b91e status=failed gas=120000 logs=2
failed_receipts=1 gas=120000 logs=2
```

## How it works

`receipt_parser.py` loads a JSON document, accepts either a top-level array or an object with a `receipts` array, and maps each entry into a frozen `Receipt` dataclass. The dataclass stores the transaction hash, gas used, log count, and success flag.

Gas values can be decimal integers, decimal strings, or `0x`-prefixed hex strings. Status values can be booleans, integers, `0x0`/`0x1`, or `success`/`failed` strings. Invalid entries raise a `ReceiptError` and exit with status 1.

## Input format

Each receipt needs `transactionHash`, `status`, and `gasUsed`. `logs` is optional and defaults to an empty list.

```text
transactionHash  status  gasUsed  logs
0x8f4c...        0x0     0x1d4c0  two log entries
```

The top-level document can be a list or an object with a `receipts` list.

## Options

| Flag | Description |
| --- | --- |
| `--failed-only` | Print only receipts whose status is failed. Summary counts still cover the whole file. |
| `-h`, `--help` | Show command help and exit. |

The positional argument is the path to a receipts JSON file.

## Output format

Each selected receipt prints one line:

```text
<short-hash> status=<ok|failed> gas=<integer> logs=<integer>
```

The final line is a summary. Without `--failed-only` it reports all receipts; with the flag it reports failed receipts and their gas/log totals.

## Development and tests

The project uses only the Python standard library.

```sh
python -m unittest discover -s tests -v
python -m py_compile receipt_parser.py
```

Test coverage includes hex quantity parsing, status normalization, invalid payloads, CLI filtering, and summary formatting.

## Limitations

The parser expects already-exported receipt JSON. It does not talk to an RPC endpoint, validate transaction signatures, or decode event topics. Log entries are counted, not interpreted.

## License

MIT. See `LICENSE`.
