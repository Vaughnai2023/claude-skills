"""Tests for guard-git.sh. Commands are only passed in as text; none of them is run.

Usage: python3 test_guard.py path/to/guard-git.sh [more copies...]
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# Risky: must be blocked (exit 2)
BLOCK = ['git -C "/a & b" push origin main',
 'git -C "/a & b" reset --hard',
 'git -C "/a & b" push --force',
 'git push -o "a;b" origin main',
 "git -C '/a | b' push origin main",
 'git -C /a\\ \\&\\ b push origin main',
 'git -C "/x/My log folder" push origin main',
 'git -C "/x/git log stuff" reset --hard',
 'git commit -m "a; b" && git push origin main',
 'git commit -m "it\'s done" && git push --force',
 'git commit -m "line one\nsee git commit x" && git push origin main',
 'git commit -m "$(cat <<\'EOF\'\nIt\'s a fix\nEOF\n)" && git push origin main',
 'bash -c "cd x; git push origin main"',
 'X="a;b" git push origin main',
 'git add "a & b.txt" .env',
 'git -C "/a & b" clean -fd',
 'git -c "x=a;b" push --force',
 'echo "$(git push origin main)"',
 "cat > f <<E\ndon't\nE\ngit push origin main",
 'git push origin main',
 'git push --force origin fix/x',
 'git push -f',
 'git push -uf origin x',
 'git push origin HEAD:main',
 'git push origin +main',
 'git push origin +fix/x',
 'git push origin refs/heads/main',
 'git push --force-with-lease',
 'git push origin x -f',
 'git -C "/Users/v/My Folder" push --force',
 'git -C "/Users/v/My Folder" push origin main',
 'git push "origin" "main"',
 "git push origin 'main'",
 'git add . && git commit -m "x" && git push origin main',
 'git commit -m x\ngit push origin main',
 'git push \\\n  origin main',
 '(git push origin main)',
 'git push origin main 2>&1 | tail -3',
 'git push 2>&1 origin main',
 "bash -c 'git push origin master'",
 'git commit --no-verify -m x',
 'git push --no-verify',
 'git reset --hard HEAD~1',
 'git reset HEAD~1 --hard',
 'git clean -fd',
 'git clean -d -f',
 'git filter-branch x',
 'git filter-repo x',
 'git add .env',
 'git clean --force',
 'git push origin main:main',
 'git add ".env"',
 'git add src/.env.local',
 'git add a.ts .env.production && git commit -m x',
 'cd /x && git push origin main',
 'git commit -n -m "wip"',
 'git commit -anm "wip"',
 'git push origin heads/main',
 'git push --mirror origin',
 'git push --mirror',
 'git push --all origin',
 'git add .env*',
 'git add {.env,.env.local}',
 'git add .env.staging',
 'git add .env.development.local',
 'git stage .env',
 'git add -- .env',
 'git add -f ./.env',
 'git add -A .env',
 '! git push origin main',
 'if ! git push origin main; then echo no; fi',
 'if git push origin main; then echo ok; fi',
 'for i in 1 2 3; do git push origin main && break; sleep 2; done',
 'while ! git push -f; do sleep 1; done',
 'git branch --show-current | xargs -I{} git push --force origin {}',
 'git --no-pager push origin main',
 'GIT_SSH_COMMAND="ssh -i ~/.ssh/k; x" git push origin main',
 'env GIT_TRACE=1 git push origin main',
 'sudo git push origin main',
 '/usr/bin/git push origin main',
 'command git push origin main',
 'git push origin main &> /tmp/log',
 'git push origin main >/dev/null 2>&1',
 'git push origin main>/tmp/x',
 'git push origin main &',
 'git push origin main 2>&1 | tee log',
 'git push origin main|cat',
 'git push origin main;ls',
 'git push origin main&&ls',
 'git push origin main # ok',
 'git push\torigin\tmain',
 'git  push  origin  main',
 'git push -u origin main',
 'git push --set-upstream origin master',
 'git push origin HEAD:refs/heads/main',
 'git push origin main --tags',
 'git push --tags origin main',
 'git push origin fix/x:main',
 'git push origin :main',
 'git push origin --delete main',
 'git push origin dev main',
 'git push https://github.com/a/b.git main',
 'git push git@github.com:a/b.git HEAD:main',
 'git commit -m "$(cat <<\'EOF\'\nFix it\'s broken\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git push origin main',
 'git commit -m "$(cat <<\'EOF\'\nAdd thing\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"\ngit push --force-with-lease',
 'git commit -m "$(cat <<\'EOF\'\nSay "hi" & don\'t\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git add .env',
 'git commit -m "$(cat <<\'EOF\'\nx\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git reset --hard HEAD~1',
 'git commit -m "a\n\nb" && git push origin main',
 "git commit -m 'a\n\nb' && git push -f",
 'git commit -m \'it\'"\'"\'s\' && git push origin main',
 "git commit -m 'it'\\''s' && git push origin main",
 'git commit -m "say \\"hi\\"" && git push origin main',
 'git commit -m "$(printf \'a\\n\\nb\')" && git push origin main',
 'git commit -m "é ü 日本語 🚀" && git push origin main',
 'git -C "/Users/v/Café – 日本" push origin main',
 'git -C "$HOME/My Repo" push origin main',
 'git -C ~/x -c user.name="A B" push origin main',
 'git --git-dir=/x/.git --work-tree=/x push origin main',
 'git --git-dir "/x y/.git" push origin main',
 'cd "/a b" && git add -A && git commit -qm "x" && git push -q origin main',
 'ssh host "cd app && git fetch && git reset --hard origin/main"',
 'git fetch origin && git reset --hard origin/main',
 'git stash && git reset --hard',
 'git clean -xdf',
 'git clean -ffdx',
 'git clean -x -d -f',
 'git clean -d --force',
 'git submodule foreach git reset --hard',
 'git submodule foreach --recursive git clean -xfd',
 'git rebase main --exec "git push origin main"',
 'git merge --no-verify x',
 'git commit --amend --no-edit --no-verify',
 'git commit -am "x" --no-verify',
 'git push origin +HEAD:main',
 'git push origin +HEAD',
 'git push --force-if-includes --force-with-lease',
 'git push -qf origin x',
 'git push origin x --force',
 'git-filter-repo --path x',
 'git filter-branch --force --index-filter "git rm --cached x" HEAD',
 'npm version patch && git push origin main --follow-tags',
 'git log | head; git push origin main',
 'git log --oneline -3 && git push origin main',
 'git status\r\ngit push origin main',
 '{ git push origin main; }',
 '[ -d x ] && git push origin main || true',
 'git push origin main || git push --force origin main',
 'git push "origin" "HEAD:main"',
 'git push origin HEAD:main --no-thin',
 'echo "x" # don\'t\ngit push origin main',
 "echo don\\'t && git push origin main",
 'git push origin \\\n main',
 'git \\\n  push \\\n  origin \\\n  main',
 'timeout 60 git push origin main',
 'nohup git push origin main',
 'OUT=$(git push origin main 2>&1); echo $OUT',
 'OUT=`git push origin main`',
 'git reset --hard',
 'git reset -q --hard HEAD',
 'git checkout x && git reset origin/x --hard',
 'bash -c "git status\ngit push origin main"',
 "sh -c 'cd x\ngit reset --hard'",
 'git submodule foreach "git clean -fd"',
 'git push --all']

# Safe: must be allowed (exit 0)
ALLOW = ['git -C "/a & b" push -u origin fix/x && gh pr create --base main',
 'git commit -m "stop push to main; add .env -f" && git push -u origin fix/x',
 'cat >> log.md <<E\nWe don\'t push to main\nE\ngit add log.md && git commit -m "it\'s logged" && git push -u origin x && gh pr create --base main',
 'git commit -m "undo the reset --hard idea"',
 'git -C "/a & b" status; rm -f x',
 'git push -u origin x && gh pr create --title "Fix; push -f & main" --base main',
 'git log --grep "push main"',
 'git push origin x && echo "live on main"',
 'git commit -m "$(cat <<\'EOF\'\nDon\'t push to main; use -f never\nEOF\n)" && git push',
 'git push -u origin fix/x && gh pr create --base main --title x',
 'git push -u origin fix/x; rm -f /tmp/a',
 'git push -u origin fix/x\nrm -f /tmp/a',
 'git push origin develop',
 'git push -u origin fix/main-menu',
 'git push origin feat/main',
 'git commit -m "push to main later"',
 'git add .env.example',
 'git add src/a.ts && echo K=1 >> .env',
 'cat >> log.md <<E\nWe blocked force-push -f and push to main\nE\ngit add log.md && git commit -m log',
 'git switch main && git pull',
 'git fetch origin main',
 'git status',
 'git clean -n my-file',
 'rm -f x && git status',
 'git push 2>&1 | grep -f pat',
 'ls',
 'git stash push -- main',
 'git diff main -- .env',
 'git push origin fix/x && git switch main',
 'git commit -m "Title\n\nBody text" && git push -u origin fix/x && gh pr create --base main --title "T" --body "B"',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Title\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')" && git push -u origin fix/x && gh pr create --base main --title "T" --body "B"',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Title\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')" && git push -u origin fix/x && gh pr create --base main --fill',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Title\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')"\n'
 'git push -u origin fix/x && gh pr create --base main --title "T" --body "B"',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Title\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')" && git push -u origin fix/x\n'
 'gh pr create --base main --title "T" --body "B"',
 'git commit -m "$(cat <<\'EOF\'\nTitle\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git push -u origin fix/x && rm -f /tmp/m',
 'git commit -m "$(cat <<\'EOF\'\nTitle\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git push -u origin fix/x; git switch main',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Title\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')" && git push -u origin fix/x && git fetch origin main',
 'git commit -m "$(cat <<\'EOF\'\nTitle\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git push 2>&1 | tail -3',
 'git commit -m "$(cat <<\'EOF\'\nIt\'s a fix; don\'t & won\'t\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
 'git commit -m "$(cat <<\'EOF\'\nTitle\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)" && git push -u origin fix/x',
 'git commit -m "docs: explain git push to main"',
 'git commit -m "Block git push --force in hook"',
 'git commit -m "docs: never git add .env"',
 'git commit -m "explain why --no-verify is blocked"',
 'git log --grep="--no-verify"',
 'git log --grep "git push origin main"',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Stop risky git commands\n'
 '\n'
 '- git push origin main is now blocked\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')"',
 'git commit -m "$(cat <<\'EOF\'\n'
 'Guard\n'
 '\n'
 '- `git reset --hard` and `git clean -fd` blocked\n'
 '\n'
 'Co-Authored-By: Claude <noreply@anthropic.com>\n'
 'EOF\n'
 ')"',
 'git commit -m "$(cat <<\'EOF\'\nGuard\n\n- block --no-verify\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
 'git commit -m "$(cat <<\'EOF\'\nGuard\n\n- block git commit --no-verify\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
 'git commit -m "$(cat <<\'EOF\'\nAdd .env to gitignore\n\nStops push to main\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
 'grep -rn "git push origin main" .',
 'grep -rn "git push --force" docs/',
 'rg "git reset --hard" -l',
 'echo "Never run git push origin main"',
 "cat > README.md <<'EOF'\n# Setup\n```\ngit clone x\ngit add .\ngit push -u origin main\n```\nEOF",
 "cat >> notes.md <<'EOF'\nUndo with git reset --hard HEAD~1\nEOF",
 'gh pr create --base main --title "x" --body "Undo with git reset --hard"',
 'gh pr create --base main --title "x" --body "$(cat <<\'EOF\'\n## Summary\n- Stops git push to main\nEOF\n)"',
 'git push -u origin feat/x  # then open PR into main',
 'git push -u origin feat/x # not -f',
 'git add .gitignore # so .env is ignored',
 '# git push origin main is not allowed\ngit status',
 'git push -u origin feat/x # PR to main, later',
 'git checkout -b fix/push main',
 'git switch -c fix/pre-push main',
 'git worktree add ../push main',
 'git diff main -- hooks/pre-push main',
 'git show main:hooks/pre-push',
 'brew install git-filter-repo',
 'pip install git-filter-repo',
 'git clean -ndf',
 'git clean -nd',
 'git clean -n -- src',
 'git clean --dry-run -d',
 'git push --follow-tags',
 'git push --follow-tags origin fix/x',
 'git push origin v1.2.3',
 'git push --tags',
 'git push origin --delete fix/x',
 'git push -u origin "$(git branch --show-current)" && gh pr create --base main --fill',
 'git push -u origin HEAD && gh pr create --base main --title "T" --body "B"',
 'git push origin main:backup',
 'git push -u origin fix/main',
 'git push origin main-2',
 'git push origin feature/master-data',
 'git pull origin main && git push',
 'git pull --rebase origin main && git push origin fix/x',
 'git push -u origin x 2>&1 | grep -v main',
 'git push -u origin x > /tmp/main',
 'git push -u origin x || echo "main failed"',
 'git push -o ci.skip origin x',
 'git push -o merge_request.target=main origin x',
 'git rm --cached .env',
 'git check-ignore .env',
 'git add .gitignore && echo ".env" >> .gitignore',
 'git add .env.example .env.sample',
 'git add . ":!.env"',
 "git add . ':(exclude).env'",
 'git add .envrc',
 'git add src/env.ts',
 'git diff --cached --name-only | grep -E "^\\.env" ; true',
 'git ls-files | grep .env',
 'git add -A && git status --short',
 'git add src/config/env/index.ts',
 'git reset --soft HEAD~1',
 'git reset HEAD file',
 'git reset',
 'git remote add origin git@github.com:a/b.git',
 'git remote set-url --push origin git@github.com:a/main',
 'git merge origin/main',
 'git rebase origin/main',
 'git checkout main',
 'git branch -f x',
 'git fetch -f',
 'git checkout -f x',
 'git stash push -m "wip: push to main -f"',
 'git tag -f v1',
 'git commit --amend --no-edit',
 'git commit -v -m x',
 'npm run build -- --force; git status',
 'bash -c "git push origin x && rm -f y"',
 'bash -c "git push -u origin x && gh pr create --base main"',
 'git config --global push.default current',
 'git config push.autoSetupRemote true',
 'git log origin/main..HEAD',
 'git commit -m "Merge main; push -f" -m "don\'t"',
 'git commit -F /tmp/msg.txt',
 'git commit -m "🚀 Déploie; push to main" && git push -u origin x',
 'docker run --rm -f x && git push',
 'find . -name "*.git" -prune -o -print',
 'ls ~/git main',
 'git -C "/a b" log --grep "push --force"',
 'git --git-dir "/x/.git" commit -m "push to main"',
 'git cherry-pick x && git push origin release/main',
 'git notes add -m "ignore .env"',
 'git tag -a v1 -m "add .env docs"',
 'git tag -a v1 -m "first push to main"',
 'git revert --no-edit HEAD && git push origin fix/x',
 'git merge x -m "push to main"',
 'git merge --no-ff x -m "Merge: push main fix"',
 'git submodule update --init --recursive',
 'git rebase main',
 'git rebase -i --exec "git status" main',
 'git push --tags origin']

# Known gaps, left to the pre-push hook, which sees the real branch being pushed:
#   !git push origin main
#   echo main | xargs git push origin
#   echo main | xargs -I{} git push origin {}
#   python3 -c "import os; os.system('git push origin main')"
#   git subtree push --prefix dist origin main
#   git push origin $(echo main)


def run(guard, command, description="Undo with git reset --hard, then git push origin main"):
    data = {"tool_name": "Bash", "tool_input": {"command": command, "description": description}}
    return subprocess.run(["sh", guard], input=json.dumps(data).encode(), capture_output=True).returncode


def main():
    bad = 0
    for guard in sys.argv[1:]:
        cases = [(2, c) for c in BLOCK] + [(0, c) for c in ALLOW]
        # Copies that allow going live on purpose (awk -v CANALLOW=1)
        live = "CANALLOW=1" in open(guard).read()
        cases.append((0 if live else 2, "git switch main && ALLOW_MAIN_PUSH=1 git push origin main"))
        cases.append((2, "ALLOW_MAIN_PUSH=1 git push --force origin main"))
        cases.append((2, 'git commit -m "ALLOW_MAIN_PUSH=1" && git push origin main'))
        with ThreadPoolExecutor(4) as pool:
            got = list(pool.map(lambda c: run(guard, c[1]), cases))
        for (want, command), code in zip(cases, got):
            if code != want:
                bad += 1
                print(f"FAIL {guard}: wanted {want}, got {code}: {command!r}")
        start = time.time()
        big = "cat > f <<E\n" + 'some "text" & more; not a push\n' * 7000 + "E\ngit push origin main"
        if run(guard, big) != 2 or time.time() - start > 5:
            bad += 1
            print(f"FAIL {guard}: long command missed or too slow")
        print(f"{guard}: {len(cases) + 1} cases")
    print("failures:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
