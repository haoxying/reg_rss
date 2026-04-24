"""CLI entry: `python -m regscan [--config sources.yaml]`."""
from __future__ import annotations

import argparse
import logging
import sys

from .digest import write
from .scanner import ScanConfig, scan


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Banking regulator feed scanner")
    p.add_argument("--config", default="sources.yaml", help="Path to sources.yaml")
    p.add_argument("-v", "--verbose", action="count", default=0,
                   help="Increase log verbosity (-v, -vv)")
    args = p.parse_args(argv)

    level = max(logging.DEBUG, logging.WARNING - args.verbose * 10)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    cfg = ScanConfig.from_yaml(args.config)
    items = scan(cfg)
    out_path = write(items, cfg.digest_dir)
    relevant = sum(1 for i in items if i.relevant)
    print(f"Wrote {out_path} ({relevant} relevant / {len(items)} new)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
