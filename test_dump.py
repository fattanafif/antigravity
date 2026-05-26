import os, json, requests
from pathlib import Path

AUTH_DIR = Path("auth")
token = None
for d in AUTH_DIR.iterdir():
    if d.is_dir() and (d / "account.json").exists():
        data = json.loads((d / "account.json").read_text(encoding="utf-8"))
        if data.get("val"):
            token = data["val"]
            break

if not token:
    print("No valid token found in auth/ folder.")
    exit(1)

AG_USER_AGENT = "antigravity/1.107.0"
AG_LOADASSIST_URL = "https://cloudcode-pa.googleapis.com/v1internal:loadCodeAssist"
def _ag_get_project_id(token):
    try:
        r = requests.post(AG_LOADASSIST_URL,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": AG_USER_AGENT,
                "Content-Type": "application/json",
                "x-request-source": "local",
            },
            json={"metadata": {"ideType": 9, "platform": 2, "pluginType": 5}, "mode": 1},
            timeout=12)
        if r.ok:
            return r.json().get("cloudaicompanionProject")
    except:
        pass
    return None

project_id = _ag_get_project_id(token)
body = {"project": project_id} if project_id else {}

AG_QUOTA_URL = "https://cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels"
r = requests.post(AG_QUOTA_URL,
    headers={
        "Authorization": f"Bearer {token}",
        "User-Agent": AG_USER_AGENT,
        "Content-Type": "application/json",
        "X-Client-Name": "antigravity",
        "X-Client-Version": "1.107.0",
        "x-request-source": "local",
    },
    json=body,
    timeout=15)

if r.ok:
    data = r.json()
    models = data.get("models", {})
    print(f"{'MODEL_KEY':<30} | {'DISPLAY_NAME':<30} | {'FRAC':<6} | {'RESET_TIME'}")
    print("-" * 100)
    for k, v in models.items():
        disp = v.get("displayName", "")
        qi = v.get("quotaInfo", {})
        frac = qi.get("remainingFraction", "N/A")
        reset = qi.get("resetTime", "N/A")
        print(f"{k:<30} | {disp:<30} | {str(frac)[:6]:<6} | {reset}")
else:
    print(f"Error {r.status_code}: {r.text}")
