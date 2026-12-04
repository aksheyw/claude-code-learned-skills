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
rm -rf "$D"; echo "RESULT: $pass passed, $fail failed"; [ $fail -eq 0 ]
