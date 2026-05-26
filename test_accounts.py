import os, json, requests
from pathlib import Path

AUTH_DIR = Path("auth")
AG_USER_AGENT = "antigravity/1.107.0"
AG_LOADASSIST_URL = "https://cloudcode-pa.googleapis.com/v1internal:loadCodeAssist"
AG_QUOTA_URL = "https://cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels"

print(f"{'EMAIL':<30} | {'FRAC Gemini 3.1 Pro (High)'}")
print("-" * 50)

for d in AUTH_DIR.iterdir():
    if d.is_dir() and (d / "account.json").exists():
        data = json.loads((d / "account.json").read_text(encoding="utf-8"))
        token = data.get("val")
        email = data.get("name", "Unknown")
        if not token:
            continue

        try:
            r = requests.post(AG_LOADASSIST_URL,
                headers={
                    "Authorization": f"Bearer {token}",
                    "User-Agent": AG_USER_AGENT,
                    "Content-Type": "application/json",
                    "x-request-source": "local",
                },
                json={"metadata": {"ideType": 9, "platform": 2, "pluginType": 5}, "mode": 1},
                timeout=5)
            project_id = r.json().get("cloudaicompanionProject") if r.ok else None
            
            body = {"project": project_id} if project_id else {}
            r2 = requests.post(AG_QUOTA_URL,
                headers={
                    "Authorization": f"Bearer {token}",
                    "User-Agent": AG_USER_AGENT,
                    "Content-Type": "application/json",
                    "X-Client-Name": "antigravity",
                    "X-Client-Version": "1.107.0",
                    "x-request-source": "local",
                },
                json=body,
                timeout=5)

            if r2.ok:
                models = r2.json().get("models", {})
                m = models.get("gemini-3.1-pro-high", {})
                qi = m.get("quotaInfo", {})
                frac = qi.get("remainingFraction", "1.0")
                print(f"{email:<30} | {frac}")
            else:
                print(f"{email:<30} | Error: {r2.status_code}")
        except Exception as e:
            print(f"{email:<30} | Exception: {e}")
