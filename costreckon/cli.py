"""costreckon command line.

  costreckon audit LOG.jsonl [--format text|json] [--prices TABLE.json]
                             [--out FILE]
  costreckon verify BEFORE.jsonl AFTER.jsonl [--format text|json]
                             [--prices TABLE.json] [--out FILE]

Exit codes: 0 = audit/verify completed; 2 = usage or input error.
Auditing never fails on findings — waste in the log is the report,
not an error.
"""
import argparse
import sys

from .audit import audit_file
from .prices import load_price_table
from .report import render_text, to_json
from .verify import render_verify_text, verify_files
import json as _json


def _emit(text, out):
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="costreckon",
        description="Offline auditor for LLM application spend: "
                    "five waste classes, measurable savings headlined, "
                    "speculative savings fenced off.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("audit", help="audit one request log (JSONL)")
    a.add_argument("log")
    a.add_argument("--format", choices=("text", "json"), default="text")
    a.add_argument("--prices", help="user-supplied price table JSON")
    a.add_argument("--out", help="write the report here instead of stdout")

    v = sub.add_parser("verify", help="diff two logs (before / after a fix)")
    v.add_argument("before")
    v.add_argument("after")
    v.add_argument("--format", choices=("text", "json"), default="text")
    v.add_argument("--prices", help="user-supplied price table JSON")
    v.add_argument("--out", help="write the report here instead of stdout")

    args = ap.parse_args(argv)
    try:
        table = load_price_table(args.prices) if args.prices else None
        if args.cmd == "audit":
            rep = audit_file(args.log, table)
            _emit(to_json(rep) if args.format == "json"
                  else render_text(rep), args.out)
        else:
            ver = verify_files(args.before, args.after, table)
            _emit(_json.dumps(ver, indent=1, sort_keys=True)
                  if args.format == "json" else render_verify_text(ver),
                  args.out)
    except (OSError, KeyError, ValueError) as exc:
        print(f"costreckon: error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
