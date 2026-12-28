#!/usr/bin/env python3
"""Direct executable launcher for Mindshift (no install required)."""

import sys

from mindshift.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
