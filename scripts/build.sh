#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

rm -rf "Agency skills for "*/ all-agency-skills.zip
tail -n +2 scripts/catalog.tsv | while IFS=$'\t' read -r number name area _; do
  [ -f "skills/$name/SKILL.md" ] || { echo "missing skills/$name/SKILL.md" >&2; exit 1; }
  mkdir -p "Agency skills for $area"
  cp "skills/$name/SKILL.md" "Agency skills for $area/$number-$name.md"
done
zip -qr all-agency-skills.zip skills
echo "built $(ls skills | wc -l | tr -d ' ') skills"
