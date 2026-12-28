#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# The examples CI runs in the ns-3 image; NS3_DIR is the ns-3 tree.
set -eu
cd "${NS3_DIR:?the ns-3 tree}"
if [[ "${1:-}" == stock ]]; then
    ./ns3 run "manet-routing-compare --protocol=AODV --RngRun=1"
else
    ./ns3 run "ara-compare --RngRun=1"
fi
