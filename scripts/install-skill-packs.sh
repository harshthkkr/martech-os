#!/usr/bin/env bash
# Install open-source Claude Code skill packs that pair well with this workspace.
#
# Each pack is cloned (or updated) into ~/.claude/skill-packs/<pack>, and every
# skill folder in it is symlinked into ~/.claude/skills/ so it is available in
# every project. Existing skills with the same name are never overwritten.
#
# Usage:
#   scripts/install-skill-packs.sh            # all packs below
#   scripts/install-skill-packs.sh seo cold   # only packs whose key matches
#   scripts/install-skill-packs.sh --list     # show packs, install nothing
#
# All packs are third-party, MIT licensed, and maintained by their authors.
# See docs/skills-catalog.md for what each one is good for.

set -euo pipefail

PACKS=(
  # key|repo|what
  "cold|growthenginenowoslawski/coldoutboundskills|Cold email + outbound ops: list building, deliverability, copy, campaign grading"
  "marketing|OpenClaudia/openclaudia-skills|78 marketing skills: SEO, content, email, ads, CRO, social, analytics"
  "seo|RomeoSEO/seo-skills|SEO, AEO/GEO and AI-search visibility audits and plans"
  "research|mvanhorn/last30days-skill|What people said about any topic in the last 30 days (Reddit, X, YouTube, HN...)"
)

PACK_DIR="${HOME}/.claude/skill-packs"
SKILLS_DIR="${HOME}/.claude/skills"

if [[ "${1:-}" == "--list" ]]; then
  for p in "${PACKS[@]}"; do IFS='|' read -r key repo what <<<"$p"; printf "%-10s %-45s %s\n" "$key" "$repo" "$what"; done
  exit 0
fi

command -v git >/dev/null || { echo "git is required"; exit 1; }
mkdir -p "$PACK_DIR" "$SKILLS_DIR"

filters=("$@")
installed=0; skipped=0
for p in "${PACKS[@]}"; do
  IFS='|' read -r key repo what <<<"$p"
  if [[ ${#filters[@]} -gt 0 ]]; then
    match=0; for f in "${filters[@]}"; do [[ "$key" == *"$f"* ]] && match=1; done
    [[ $match -eq 1 ]] || continue
  fi
  name="${repo##*/}"
  dest="$PACK_DIR/$name"
  echo "==> $repo"
  if [[ -d "$dest/.git" ]]; then
    git -C "$dest" pull --ff-only --quiet || echo "    (could not update, keeping current copy)"
  else
    git clone --depth 1 --quiet "https://github.com/$repo.git" "$dest"
  fi
  while IFS= read -r skill_md; do
    skill_dir="$(dirname "$skill_md")"
    skill_name="$(basename "$skill_dir")"
    target="$SKILLS_DIR/$skill_name"
    if [[ -e "$target" || -L "$target" ]]; then
      skipped=$((skipped + 1))
      continue
    fi
    ln -s "$skill_dir" "$target"
    installed=$((installed + 1))
  done < <(find "$dest" -name SKILL.md -not -path '*/node_modules/*' -not -path '*/.git/*')
done

echo
echo "Linked $installed new skill(s) into $SKILLS_DIR ($skipped skipped: a skill with that name already exists)."
echo "Restart Claude Code to pick them up. Update later by re-running this script."
