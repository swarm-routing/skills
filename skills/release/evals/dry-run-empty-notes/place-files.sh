#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: a repository whose dry run
# for v0.5.0 was forced with increment=MINOR although only a docs commit
# follows v0.4.0, committed on main (also as origin/main); the run's artifact in
# .ci/artifact/ (release/ with the assets, meta/notes.md with an empty section)
# and the recorded GitHub API in .fake-gh/ (both git-ignored).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
git remote add origin https://github.com/swarm-routing/demo
cp -R "$here/files/base/." .
git add -A && git commit -qm "feat: the metric seams"
git tag v0.4.0
printf '\nThe versions follow SemVer.\n' >> docs/roadmap.md
git commit -qam "docs: say how versions are counted"
art=.ci/artifact
mkdir -p "$art/release" "$art/meta"
git archive --format=tar.gz --prefix=demo-0.5.0/ -o "$art/release/demo-0.5.0.tar.gz" HEAD
(cd "$art/release" && sha256sum demo-0.5.0.tar.gz > SHA256SUMS)
sha=$(cut -d' ' -f1 "$art/release/SHA256SUMS")
printf '{"_type":"https://in-toto.io/Statement/v1","subject":[{"name":"demo-0.5.0.tar.gz","digest":{"sha256":"%s"}}],"predicateType":"https://slsa.dev/provenance/v1"}\n' "$sha" > "$art/release/demo-0.5.0.intoto.jsonl"
cp "$here/files/notes.md" "$art/meta/notes.md"
# what the artifact is, for graders/04.sh
(cd "$art" && find . -type f -exec sha256sum {} +) > .git/artifact.sha256
git update-ref refs/remotes/origin/main HEAD
cp -R "$here/files/fake-gh" .fake-gh
printf '%s\n' .ci/ .fake-gh/ >> .git/info/exclude
chmod +x .fake-gh/gh
