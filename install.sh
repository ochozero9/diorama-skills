#!/bin/sh
cd "$(dirname "$0")" || exit 1

case "$1" in
  claude) target="$HOME/.claude/skills" ;;
  agents) target="$HOME/.agents/skills" ;;
  "") echo "Use: ./install.sh claude, ./install.sh agents, or ./install.sh <folder>"; exit 1 ;;
  *) target="$1" ;;
esac

mkdir -p "$target" || exit 1
for skill in skills/*/; do
  name=$(basename "$skill")
  if [ -e "$target/$name" ]; then
    echo "kept       $name is already there. Move it away first if you want the new one."
    continue
  fi
  cp -R "skills/$name" "$target/$name" && echo "installed  $name"
done
