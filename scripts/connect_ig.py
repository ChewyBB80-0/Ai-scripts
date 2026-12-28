"""Connect one channel's Instagram. Run it yourself: the token is typed hidden and never printed.

    venv/bin/python scripts/connect_ig.py thisseriesexe

Checks the token belongs to that channel's handle, then saves it in .env.
"""
import getpass, os, sys
from pathlib import Path

import requests

acc_id = sys.argv[1]
if len(sys.argv) > 3:                      # standalone: <id> <handle> <folder that holds .env>
    handle, ROOT = sys.argv[2], Path(sys.argv[3]).resolve()
else:
    ROOT = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(ROOT))
    from accounts import get_account
    handle = get_account(acc_id).handle
handle = "@" + handle.lstrip("@")
token = getpass.getpass(f"Paste the Instagram token for {handle} (it stays hidden), then Enter: ").strip()
r = requests.get("https://graph.instagram.com/me", timeout=30, params={"fields": "user_id,username", "access_token": token})
if not r.ok:
    sys.exit(f"Instagram refused that token ({r.status_code}). Nothing was saved.")
me = r.json()
if me.get("username", "").lower() != handle.lstrip("@").lower():
    sys.exit(f"That token is for @{me.get('username')}, not {handle}. Nothing was saved.")
names = (f"IG_USER_ID_{acc_id.upper()}", f"IG_ACCESS_TOKEN_{acc_id.upper()}")
env = ROOT / ".env"
keep = [l for l in (env.read_text(encoding="utf-8").splitlines() if env.exists() else []) if not l.startswith(tuple(n + "=" for n in names))]
tmp = env.with_name(".env.tmp")
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write("\n".join(keep + [f"{names[0]}={me['user_id']}", f"{names[1]}={token}"]) + "\n")
tmp.replace(env)
print(f"Connected @{me['username']}. Saved to .env.")
