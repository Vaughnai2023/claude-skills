#!/bin/sh
# github-ready: stops Claude running risky git commands.
# Claude Code sends the command as JSON on stdin. Exit 2 blocks it and the
# message below goes back to Claude so it can take the safe route instead.
#
# The text is cut into single commands (at ; & | and new lines) and each one is
# checked alone, so "main" or "-f" in a later command is not a false alarm.
# Quotes are dropped, so git add ".env" is caught like git add .env.

cmds=$(tr '\n' ' ' | sed \
  -e 's/\\\\\\n/ /g' \
  -e 's/\\\\//g' \
  -e 's/\\[nr]/;/g' \
  -e 's/\\t/ /g' \
  -e 's/\\"//g' \
  -e "s/'//g" \
  -e 's/"/;/g' \
  -e 's/[0-9]*>&[0-9-]*/ /g' \
  -e 's/[(){}`]/ /g' | tr ';&|' '\n\n\n' | grep -E '(^|[ /])git[ -]')

[ -n "$cmds" ] || exit 0

block() {
  echo "Blocked by the project's git safety rules: $1" >&2
  exit 2
}

has() { printf '%s\n' "$1" | grep -Eq -- "$2"; }

# Commit messages and searches may mention "push" or ".env" without doing it
real=$(printf '%s\n' "$cmds" | grep -Ev 'git .*(commit|stash|log|grep) ')
pushes=$(printf '%s\n' "$real" | grep -E 'git .*push( |$)')
adds=$(printf '%s\n' "$real" | grep -E 'git .*add ')

has "$pushes" 'push .*(--force| -[a-zA-Z]*f[a-zA-Z]*( |$)| \+[^ ])|push (--force|-[a-zA-Z]*f[a-zA-Z]*( |$)|\+[^ ])' &&
  block "force-pushing overwrites work on GitHub. Push normally, or ask the owner."

has "$pushes" 'push (.*[ :+])?(refs/heads/)?(main|master)( |>|$)' &&
  block "pushing straight to main. Push your branch and open a pull request instead."

has "$cmds" 'git .*--no-verify' &&
  block "--no-verify skips the secret check. Fix what the check found instead."

has "$cmds" 'git .*reset .*--hard|git .*clean (.* )?(-[a-zA-Z]*f|--force)|git.*filter-(branch|repo)' &&
  block "this can permanently delete work. Ask the owner first."

has "$adds" 'add (.*[ /])?\.env(\.local|\.production)?( |$)' &&
  block ".env holds secrets and must never be committed."

exit 0
