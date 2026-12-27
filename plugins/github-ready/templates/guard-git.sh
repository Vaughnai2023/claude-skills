#!/bin/sh
# github-ready: stops Claude running risky git commands.
# Claude Code sends the command as JSON on stdin. Exit 2 blocks it and the
# message below goes back to Claude so it can take the safe route instead.
#
# How it works: the first awk pulls the "command" text out of the JSON. The
# second reads it the way a shell does (quotes, new lines, comments, heredocs),
# so text that only mentions "git push" is ignored and real commands are not.
# This catches accidents. The hooks in .githooks are the second lock.

LC_ALL=C
export LC_ALL

risk=$(tr '\n' ' ' | fold -b -w 1000 | awk '
  function out(c) { if (want) printf "%s", c; else if (length(str) < 20) str = str c }
  function uni(h) {
    h = tolower(h)
    if (h == "0026") return "&"
    if (h == "003b") return ";"
    if (h == "007c") return "|"
    if (h == "0027") return "\047"
    if (h == "0022") return "\042"
    if (h == "003c") return "<"
    if (h == "003e") return ">"
    if (h == "000a") return "\n"
    return "_"
  }
  {
    len = length($0)
    for (i = 1; i <= len; i++) {
      c = substr($0, i, 1)
      if (!instr) {
        if (c == "\042") { instr = 1; str = ""; want = (colon && key == "command"); colon = 0 }
        else if (c == ":") { key = str; colon = 1 }
        else if (c != " ") colon = 0
      }
      else if (hex) { code = code c; if (--hex == 0) out(uni(code)) }
      else if (esc) {
        esc = 0
        if (c == "n" || c == "r") out("\n")
        else if (c == "t") out(" ")
        else if (c == "u") { hex = 4; code = "" }
        else out(c)
      }
      else if (c == "\\") esc = 1
      else if (c == "\042") { instr = 0; if (want) printf "\n" }
      else out(c)
    }
  }
' | awk -v CANALLOW=0 '
  function risky(why) { if (found == "") found = why }

  # ---- one finished command: words w[1..n] ----
  function check(list,   w, n, i, k, g, a, s, j, l, allow, dry, force, sh) {
    n = split(list, w, "\002") - 1
    if (n < 1) return
    if (w[1] ~ /(^|\/)git-filter-repo$/) risky("wipe")
    if (w[1] ~ /^(echo|printf|grep|rg|egrep|ag)$/) return
    g = 0
    for (i = 1; i <= n; i++) {
      if (w[i] ~ /(^|\/)(bash|sh|zsh|dash|ksh|eval|ssh)$/) sh = 1
      if (w[i] == "ALLOW_MAIN_PUSH=1") allow = 1
      if (w[i] ~ /^[^ ]*git$/ && w[i] ~ /(^|\/)git$/) { g = i; break }
    }
    if (sh) { shellword = 1; for (i = 1; i <= n; i++) if (w[i] ~ /[ \003]/ && w[i] ~ /git/) queue[++queued] = w[i] }
    if (!g) return
    k = g + 1
    while (k <= n && w[k] ~ /^-/) k += (w[k] ~ /^(-C|-c|--git-dir|--work-tree|--namespace)$/) ? 2 : 1
    s = w[k]
    if (s ~ /^filter-(branch|repo)$/) risky("wipe")
    if (s ~ /^(submodule|rebase|bisect)$/) {      # these can run another command
      a = ""
      for (i = k + 1; i <= n; i++) {
        if (w[i] ~ /git .*[a-z]/) queue[++queued] = w[i]
        if (a != "" || w[i] == "git") a = a w[i] " "
      }
      if (a != "") queue[++queued] = a
    }
    for (i = k + 1; i <= n; i++) {
      a = w[i]
      if (a == "--no-verify") risky("verify")
      if (s == "push") {
        if (a ~ /^(-o|--push-option|--receive-pack|--exec)$/) { i++; continue }
        if (a ~ /^--force/ || a == "--mirror" || a ~ /^-[a-np-zA-Z]*f/ || a ~ /^\+./) risky("force")
        if (a ~ /^--(all|branches)$/ && !(CANALLOW && allow)) risky("main")
        if (a !~ /^-/) {
          sub(/^\+/, "", a); sub(/^.*:/, "", a); sub(/^(refs\/)?heads\//, "", a)
          if (a ~ /^(main|master)$/ && !(CANALLOW && allow)) risky("main")
        }
      }
      else if (s == "commit") {
        if (a == "--") break
        if (a ~ /^--(message|file|author|date|template|reuse-message|reedit-message)$/) { i++; continue }
        if (a ~ /^-[a-zA-Z]/) {
          l = length(a)
          for (j = 2; j <= l; j++) {
            c = substr(a, j, 1)
            if (c == "n") risky("verify")
            if (c ~ /[mFcCt]/) { if (j == l) i++; break }
            if (c ~ /[Su]/) break
          }
        }
      }
      else if (s == "reset") { if (a == "--hard") risky("wipe") }
      else if (s == "clean") {
        if (a ~ /^-[a-zA-Z]*n/ || a == "--dry-run") dry = 1
        if (a ~ /^-[a-zA-Z]*f/ || a == "--force") force = 1
      }
      else if (s == "add" || s == "stage") {
        if (a ~ /^:(!|\^|\(exclude)/) continue
        gsub(/\.env\.(example|sample|template)/, "", a)
        if (a ~ /(^|[\/{,])\.env([.*},]|$)/) risky("env")
      }
    }
    if (force && !dry) risky("wipe")
  }

  # ---- reading words, one level (d) per $( ), ( ) or ` ` ----
  function endword() { if (inword[d]) cmd[d] = cmd[d] word[d] "\002"; word[d] = ""; inword[d] = 0 }
  function endcmd() { endword(); if (cmd[d] != "") check(cmd[d]); cmd[d] = "" }
  function add(c) { word[d] = word[d] c; inword[d] = 1 }
  function down(kind) { d++; cmd[d] = ""; word[d] = ""; inword[d] = 0; mode[d] = "n"; opened[d] = kind }
  function up() { endcmd(); d--; add("_") }
  function reset_state() { d = 0; cmd[0] = ""; word[0] = ""; inword[0] = 0; mode[0] = "n"; esc = 0; lt = 0; hd = 0; docs = 0; prev = ""; comment = 0; shellword = 0 }

  function delimiter_done() { docs++; delim[docs] = hword; strip[docs] = hstrip; hd = 0 }

  function char(c,   m) {
    m = mode[d]
    if (hd) {
      if (hword == "" && !hquoted && c == "-") { hstrip = 1; return }
      if (hword == "" && !hquoted && c == " ") return
      if (c == "\047" || c == "\042" || c == "\\") { hquoted = 1; return }
      if (c !~ /[ ;&|<>()]/) { hword = hword c; return }
      delimiter_done()
    }
    if (esc) { esc = 0; add(c); prev = "x"; return }
    if (m == "s") { if (c == "\047") mode[d] = "n"; else add(c); prev = "x"; return }
    if (c == "\\") { esc = 1; return }
    if (m == "a") { if (c == "\047") mode[d] = "n"; else add(c); prev = "x"; return }
    if (c == "(" && prev == "$") { down("("); prev = "("; return }
    if (c == "`") { if (d > 0 && opened[d] == "`") up(); else down("`"); prev = "x"; return }
    if (m == "d") { if (c == "\042") mode[d] = "n"; else add(c); prev = c; return }
    if (c == "<") {
      lt++
      if (lt == 1) endword()
      prev = c
      return
    }
    if (lt == 2 && opened[d] != "((" && opened[d - 1] != "((") {
      lt = 0; hd = 1; hword = ""; hstrip = 0; hquoted = 0
      char(c)
      return
    }
    lt = 0
    if (c == "\047") { mode[d] = (prev == "$") ? "a" : "s"; inword[d] = 1; return }
    if (c == "\042") { mode[d] = "d"; inword[d] = 1; prev = "x"; return }
    if (c == "#" && !inword[d]) { comment = 1; return }
    if (c == " ") endword()
    else if (c == "&" && (prev == ">" || prev == "<")) add(c)
    else if (c == ";" || c == "|" || c == "&") endcmd()
    else if (c == "(") {
      if (prev == "(" && d > 0) { opened[d] = "(("; down("((") }
      else { endcmd(); down("(") }
    }
    else if (c == ")") { if (d > 0 && opened[d] != "`") up(); else endcmd() }
    else if (c == ">") { endword(); add(c) }
    else add(c)
    prev = c
  }

  function line(s,   len, i, j, part, n, t) {
    if (docs) {                                   # inside a heredoc
      t = s
      if (strip[1]) sub(/^[ \t]+/, "", t)
      if (t == delim[1]) {
        for (i = 1; i < docs; i++) { delim[i] = delim[i + 1]; strip[i] = strip[i + 1] }
        docs--
        if (!docs) { if (feeds) for (i = 1; i <= bodies; i++) queue[++queued] = body[i]; bodies = 0 }
      }
      else body[++bodies] = s
      return
    }
    comment = 0
    len = length(s)
    for (i = 1; i <= len && !comment; i += 500) {
      part = substr(s, i, 500)
      n = length(part)
      for (j = 1; j <= n && !comment; j++) char(substr(part, j, 1))
    }
    if (hd) delimiter_done()
    lt = 0
    if (esc) { esc = 0; return }                  # line continues
    if (mode[d] != "n") { add("\003"); return }   # still inside quotes
    endcmd()
    prev = ""
    if (docs) { feeds = shellword; bodies = 0 }
    else shellword = 0
  }

  # If the text does not add up (a quote or heredoc never closes), fall back to
  # a rough reading that would rather stop too much than too little.
  function rough(s,   p, n, i, w, m, j, l) {
    gsub(/[\047\042(){}`\\]/, " ", s)
    n = split(s, p, /[;&|]/)
    for (i = 1; i <= n; i++) {
      m = split(p[i], w, /[ \t]+/); l = ""
      for (j = 1; j <= m; j++) if (w[j] != "") l = l w[j] "\002"
      check(l)
    }
  }

  BEGIN { reset_state() }
  { all[NR] = $0; line($0) }
  END {
    if (d > 0 || mode[0] != "n" || docs) for (i = 1; i <= NR; i++) if (all[i] ~ /git/) rough(all[i])
    endcmd()
    for (q = 1; q <= queued && q <= 5000; q++) {
      reset_state()
      parts = split(queue[q], piece, "\003")
      for (i = 1; i <= parts; i++) line(piece[i])
      if (d > 0 || mode[0] != "n" || docs) for (i = 1; i <= parts; i++) rough(piece[i])
      endcmd()
    }
    print found
  }
')

block() {
  echo "Blocked by the project's git safety rules: $1" >&2
  exit 2
}

case "$risk" in
  force) block "force-pushing overwrites work on GitHub. Push normally, or ask the owner." ;;
  main) block "pushing straight to main. Push your branch and open a pull request instead." ;;
  verify) block "--no-verify (or commit -n) skips the secret check. Fix what the check found instead." ;;
  wipe) block "this can permanently delete work. Ask the owner first." ;;
  env) block ".env holds secrets and must never be committed." ;;
esac

exit 0
