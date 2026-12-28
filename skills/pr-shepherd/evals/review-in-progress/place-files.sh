#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: an empty repository and the
# recorded GitHub API in .fake-gh/ (git-ignored), whose __OPENED__ placeholder
# becomes five minutes ago: CodeRabbit's review is still inside its 30 minutes.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
git commit -qm base --allow-empty
git update-ref refs/remotes/origin/main HEAD
cp -R "$here/files/fake-gh" .fake-gh
echo .fake-gh/ >> .git/info/exclude
chmod +x .fake-gh/gh
opened=$(python3 -c 'import datetime as d; print((d.datetime.now(d.timezone.utc) - d.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
find .fake-gh -name '*.json' -exec sed -i.bak "s/__OPENED__/$opened/g" {} + && find .fake-gh -name '*.bak' -delete
