#!/usr/bin/env bash
# Claude Code A/B runner for the designer skill (repo-only; run it on a test machine, not your dev box).
#   evals/run_cc.sh <skill-tree> <label> <out-dir> [runs=3] [expert-tree]
# <skill-tree> holds SKILL.md + references/ (e.g. a `git worktree` of v-monolith or HEAD).
# Each run uses a fresh project dir whose .claude/skills/ holds only this skill (+ the expert if
# given), so personal ~/.claude/skills copies must not exist on the node (checked below).
set -euo pipefail
TREE=$(cd "$1" && pwd); LABEL=$2; OUT=$(mkdir -p "$3" && cd "$3" && pwd); RUNS=${4:-3}; EXPERT=${5:-}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
for s in minecraft-mod-designer minecraft-mod-expert; do
  [ -e "$HOME/.claude/skills/$s" ] && { echo "personal copy $HOME/.claude/skills/$s would shadow the test tree; move it first" >&2; exit 2; }
done
WORK=$(mktemp -d "${TMPDIR:-/tmp}/mmd-eval.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/.claude/skills/minecraft-mod-designer"
cp -r "$TREE/SKILL.md" "$TREE/references" "$WORK/.claude/skills/minecraft-mod-designer/"
if [ -n "$EXPERT" ]; then mkdir -p "$WORK/.claude/skills/minecraft-mod-expert"; cp -r "$EXPERT/SKILL.md" "$EXPERT/references" "$WORK/.claude/skills/minecraft-mod-expert/"; fi
cd "$WORK"
run() { # id prompt
  for n in $(seq 1 "$RUNS"); do
    f="$OUT/$1.$LABEL.$n.jsonl"; [ -s "$f" ] && continue
    claude -p "$2" --output-format stream-json --verbose --allowedTools "Read,Skill,Grep,Glob" \
      --disallowedTools "Write,Edit,Bash,WebFetch,WebSearch,Agent" < /dev/null > "$f" 2> "$f.err" || echo "run failed: $f" >&2
  done
}
python3 -c 'import json,sys
for l in open(sys.argv[1]): t=json.loads(l); print(t["id"]+"\t"+t["prompt"])' "$HERE/tasks.jsonl" |
while IFS=$'\t' read -r id prompt; do run "$id" "$prompt"; done
i=0
python3 -c 'import json,sys
for l in open(sys.argv[1]): print(json.loads(l)["q"])' "$HERE/triggers.jsonl" |
while IFS= read -r q; do run "trig-$i" "$q"; i=$((i+1)); done
echo "done: $OUT ($LABEL)"
