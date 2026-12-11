#!/usr/bin/env python3
"""PreToolUse(Bash): bloquea commit/push en main/develop/master/release/* y push --force.
Exit 2 + stderr = comando rechazado, Claude ve el motivo."""
import json, re, shlex, subprocess, sys

PROTEGIDAS = re.compile(r"^(main|develop|master|release/.+)$")

def bloquear(msg):
    print(f"guard-git: {msg}", file=sys.stderr)
    sys.exit(2)

def rama_actual(cwd):
    r = subprocess.run(["git", "-C", cwd, "branch", "--show-current"],
                       capture_output=True, text=True)
    return r.stdout.strip()

try:
    data = json.load(sys.stdin)
    cmd = data["tool_input"]["command"]
    cwd = data.get("cwd") or "."
except Exception:
    sys.exit(0)  # no es algo que sepamos leer: no estorbar

# Un comando puede encadenar varios (&&, ;, |): revisamos cada tramo.
for tramo in re.split(r"&&|\|\||;|\||\n", cmd):
    try:
        tok = shlex.split(tramo)
    except ValueError:
        continue
    if "git" not in tok:
        continue
    tok = tok[tok.index("git") + 1:]

    # git -C <dir> ... cambia el directorio efectivo
    dir_ = cwd
    while tok and tok[0].startswith("-"):
        if tok[0] == "-C" and len(tok) > 1:
            dir_ = tok[1]; tok = tok[2:]
        else:
            tok = tok[1:]
    if not tok:
        continue
    sub, args = tok[0], tok[1:]

    if sub == "commit":
        if "--amend" in args:
            bloquear("git commit --amend no está permitido.")
        rama = rama_actual(dir_)
        if PROTEGIDAS.match(rama):
            bloquear(f"no se commitea en la rama protegida '{rama}'.")

    elif sub == "push":
        if any(a in ("-f", "--force", "--force-with-lease", "--mirror", "--tags")
               or a.startswith("--force") or re.match(r"^-[a-zA-Z]*f[a-zA-Z]*$", a)
               for a in args):
            bloquear("push con force/mirror/tags no está permitido.")
        # destino explícito: git push origin develop / HEAD:develop / +develop
        for a in args:
            if a.startswith("-"):
                continue
            destino = a.split(":")[-1].lstrip("+")
            if PROTEGIDAS.match(destino) or a.startswith("+"):
                bloquear(f"push hacia la rama protegida '{destino}' o con '+' no está permitido.")
        rama = rama_actual(dir_)
        if PROTEGIDAS.match(rama):
            bloquear(f"no se pushea desde la rama protegida '{rama}'.")

sys.exit(0)
