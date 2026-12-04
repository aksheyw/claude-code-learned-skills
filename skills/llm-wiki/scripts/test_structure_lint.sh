#!/bin/bash
# Tests for structure-lint.py. Run: bash test_structure_lint.sh
S="$(cd "$(dirname "$0")" && pwd)/structure-lint.py"; D=$(mktemp -d); pass=0; fail=0
check() { if [ "$1" = "$2" ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $3 (got $1, want $2)"; fi; }
mkdir -p $D/ok/decisions $D/bad
printf -- '---\ntitle: a\n---\nSee [[b]], [[b|the b page]], [[b#part]], [[d-one]].\n' > $D/ok/a.md
printf -- 'Body. Code mention `[[not-a-link]]` is ignored.\n' > $D/ok/b.md
printf -- 'decision\n' > $D/ok/decisions/d-one.md
printf -- '## F1 first\n## F-2 second\n## F3 third\n' > $D/ok/_findings.md
python3 "$S" $D/ok >/dev/null; check $? 0 "clean wiki passes (alias, heading, subfolder, code span)"
printf -- 'Points at [[missing-page]].\n' > $D/bad/a.md
printf -- '## F1\n## F3\n## F2\n## F3\n' > $D/bad/_findings.md
out=$(python3 "$S" $D/bad); check $? 1 "errors give exit 1"
check "$(echo "$out" | grep -c 'broken link \[\[missing-page\]\]')" 1 "broken link found"
check "$(echo "$out" | grep -c 'comes after F3')" 1 "backwards number found"
check "$(echo "$out" | grep -c 'appears twice')" 1 "repeat found"
printf -- '## F1\n## F4\n' > $D/ok/_findings.md
out=$(python3 "$S" $D/ok); check $? 0 "gap alone is a warning"
check "$(echo "$out" | grep -c 'missing finding numbers F2, F3')" 1 "gap listed"
python3 "$S" $D/nope 2>/dev/null; check $? 2 "missing folder"
# Codex review 2026-12-04: comments, tilde fences, qualified paths, directories named .md, huge gaps
mkdir -p $D/c/decisions $D/c/archive.md
printf -- 'decision\n' > $D/c/decisions/storage.md
printf -- '<!-- ## F1 example -->\n## F1 real\n## F2\n' > $D/c/_findings.md
printf -- '~~~\n[[in-tilde-fence]]\n~~~\n<!-- [[in-comment]] -->\n[[decisions/storage]] [[storage]] [[F1]]\n' > $D/c/a.md
out=$(python3 "$S" $D/c); check $? 0 "comment, tilde fence, folder link and dir named .md are fine"
printf -- '[[missing/storage]] [[decisions]]\n' > $D/c/b.md
out=$(python3 "$S" $D/c); check $? 1 "qualified link to a missing file, and to a folder, are broken"
check "$(echo "$out" | grep -c 'broken link')" 2 "both qualified links reported"
rm $D/c/b.md
printf -- '## F1\n## F1000000000\n' > $D/c/_findings.md
out=$(python3 "$S" $D/c); check $? 0 "huge gap is a bounded warning"
check "$(echo "$out" | grep -c 'F21 \.\.\.')" 1 "gap list stops at 20"
# fix-check round: long fences, [[name.md]], fence before comment
mkdir -p $D/f
printf -- 'x\n' > $D/f/storage.md
printf -- '~~~~\n~~~\n[[inside-long-fence]]\n~~~~\n[[storage.md]]\n' > $D/f/a.md
out=$(python3 "$S" $D/f); check $? 0 "four-tilde fence holds a three-tilde line; [[storage.md]] resolves"
printf -- '```\n<!--\n```\n[[missing-after-fence]]\n<!-- real comment -->\n' > $D/f/b.md
out=$(python3 "$S" $D/f); check $? 1 "a <!-- inside a fence does not hide a later broken link"
rm -rf "$D"; echo "RESULT: $pass passed, $fail failed"; [ $fail -eq 0 ]
