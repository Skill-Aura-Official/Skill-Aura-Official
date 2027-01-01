"""Run python -B .security/check_index.py before committing. Only scans the Git index."""
import re, subprocess, sys
from pathlib import PurePosixPath

def git(*args):
    return subprocess.check_output(["git", *args])

def blocked(name, content):
    p = PurePosixPath(name.lower())
    if p.name not in {".env.example", ".env.sample", ".env.dist", ".env.template", ".env.test.example"} and (
        p.name == ".env" or p.name.startswith(".env.") or p.suffix in {".env", ".log", ".pfx", ".p12", ".session", ".key"}
        or p.name in {"cookies.txt", "cookies.json", "db.json", "anishalogs.txt", "id_rsa", "id_ed25519", "credentials.json"}
        or "serviceaccount" in p.name.replace("-","").replace("_","") and p.suffix == ".json"
    ):
        return True
    return bool(re.search(rb"-----BEGIN (?:RSA |OPENSSH |EC |ENCRYPTED )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk_live_|sb_secret_)[\w-]{20,}|(?<!\d)\d{8,11}:[\w-]{34,38}\b|AIza[\w-]{35}\b|eyJ[\w-]{12,}\.eyJ[\w-]{10,}\.[\w-]{18,}|(?im:^#?HttpOnly_?[^\n]*\t(?:TRUE|FALSE)\t)",content))

if __name__ == "__main__":
    failures = 0
    for row in git("diff","--cached","--name-only","--no-renames","--diff-filter=ACMT","-z").split(b"\0"):
        if not row:
            continue
        name = row.decode("utf8","strict")
        obj = ":" + name
        if git("cat-file","-t",obj).strip() != b"blob":
            continue
        if int(git("cat-file","-s",obj)) > 12*1024*1024 or blocked(name, git("cat-file","blob",obj)):
            failures += 1
            print("Review staged item", ascii(name)[:140], file=sys.stderr)
    sys.exit(1 if failures else 0)
