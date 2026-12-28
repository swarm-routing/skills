#!/usr/bin/env python3
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
"""pheromap.py RUN_DIR: print each pheromone table of a run, one line per node."""

import pathlib
import sys

for table in sorted(pathlib.Path(sys.argv[1]).glob("*.pheromone")):
    print(table.stem, table.read_text().split())
