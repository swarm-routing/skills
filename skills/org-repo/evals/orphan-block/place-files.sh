#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: a repository in sync with
# today's templates, then a `citing` block left in its README although the
# repository keeps citation off on purpose.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
sync=$here/../../scripts/org-sync
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
# org-sync reads the name from the remote, else from the directory, which a grader may rename
git remote add origin https://github.com/swarm-routing/pheromap
cp -R "$here/files/base/." .
printf '\n<!-- org-sync:begin develop -->\n<!-- org-sync:end develop -->\n' >> README.md
"$sync" init . --kind python --dual '' >/dev/null
"$sync" check . >/dev/null  # the repository starts in sync with today's templates
python3 - <<'EOF'
path = ".github/org-sync.toml"
text = open(path).read()
note = "# citation is off: an internal tool with no releases, nothing to cite (maintainer, 2026-11-20)\n"
assert text.count("\n[docs]") == 1
open(path, "w").write(text.replace("\n[docs]", "\n" + note + "\n[docs]"))
EOF
cat >> README.md <<'EOF'

<!-- org-sync:begin citing -->
## Releases & citing

Versions follow [SemVer](https://semver.org).
<!-- org-sync:end citing -->

## Gallery

Three example heat maps are in the wiki.
EOF
git add -A && git commit -qm base
git update-ref refs/remotes/origin/main HEAD
