"""Outside uptime check for 153 Fish sites (run by .github/workflows/uptime.yml).

Alerts the Grok Bot webhook after 2 failed runs in a row, and once more when a
site recovers. State (failure counts) is carried between runs in the Actions
cache as state.json. Messages carry no secrets and no personal data.
"""
import json, os, sys, time, urllib.request, urllib.error

CHECKS = [
    # name, url, expected status, text that must appear (optional)
    ("www", "https://www.153fishllc.com/", 200, None),
    ("apex", "https://153fishllc.com/", 301, None),
    ("candlesandcarols", "https://candlesandcarols.153fishllc.com/healthz", 200, None),
    ("possetracker", "https://possetracker.153fishllc.com/healthz", 200, '"ok"'),
    ("budget", "https://budget.153fishllc.com/health", 200, '"UP"'),
    ("gpa", "https://gpa.153fishllc.com/", 200, None),
    ("gpajourney-landing", "https://www.gpajourney.com/", 200, None),
]
HEARTBEAT = "https://www.153fishllc.com/status/heartbeat.txt"
HEARTBEAT_MAX_AGE = 20 * 60  # the server writes it every 5 minutes
STATE = "state.json"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "153fish-uptime"})
    try:
        with OPENER.open(req, timeout=20) as r:
            return r.status, r.read(65536).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # timeout, DNS, TLS
        return None, type(e).__name__


def probe(url, want, text):
    """Return None when fine, else a short reason. Two tries, 20 s apart."""
    reason = None
    for attempt in range(2):
        code, body = fetch(url)
        if code == want and (text is None or text in body):
            return None
        reason = f"HTTP {code}" if code else body
        if attempt == 0:
            time.sleep(20)
    return reason


def heartbeat():
    code, body = fetch(HEARTBEAT)
    try:
        age = int(time.time()) - int(body.strip())
    except ValueError:
        return f"heartbeat unreadable (HTTP {code})"
    return None if age <= HEARTBEAT_MAX_AGE else f"heartbeat {age // 60} min old"


def send(kind, target, message):
    print(f"ALERT {kind} {target}: {message}")
    url, secret = os.environ.get("ALERT_WEBHOOK_URL"), os.environ.get("ALERT_WEBHOOK_SECRET")
    if not url or not secret:
        print("no webhook configured; not sent")
        return True
    body = json.dumps({"source": "github-uptime", "kind": kind, "target": target, "message": message}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {secret}"})
    try:
        with urllib.request.urlopen(req, timeout=20):
            return True
    except Exception as e:
        print(f"webhook failed: {type(e).__name__}")
        return False


def main():
    try:
        state = json.load(open(STATE))
    except Exception:
        state = {}
    results = {name: (url, probe(url, want, text)) for name, url, want, text in CHECKS}
    results["server-checks"] = ("infra-web-01 heartbeat", heartbeat())
    for name, (url, reason) in results.items():
        s = state.setdefault(name, {"fails": 0, "alerted": False})
        if reason:
            s["fails"] += 1
            print(f"FAIL {name}: {reason} ({s['fails']} in a row)")
            if s["fails"] >= 2 and not s["alerted"]:
                msg = (f"server checks on infra-web-01 stopped: {reason}" if name == "server-checks"
                       else f"{name} is down from outside: {reason}")
                s["alerted"] = send("uptime", name, msg)
        else:
            print(f"ok   {name}")
            if s["alerted"]:
                if send("recovered", name, f"{name} is back up"):
                    s["alerted"] = False
            s["fails"] = 0
    json.dump(state, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    sys.exit(main())
