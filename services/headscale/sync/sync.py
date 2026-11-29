import json, os, sqlite3, time, urllib.request, urllib.error

HS_URL = os.environ.get("HEADSCALE_URL", "http://headscale:8080").rstrip("/")
API_KEY = os.environ.get("HEADSCALE_API_KEY", "")
DB_PATH = os.environ.get("HEADPLANE_DB", "/headplane/hp_persist.db")
INTERVAL = int(os.environ.get("SYNC_INTERVAL", "60"))

def hs_get(path):
    req = urllib.request.Request(HS_URL + path, headers={"Authorization": "Bearer " + API_KEY})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

def hs_post(path, body):
    req = urllib.request.Request(HS_URL + path, data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

def sync():
    try:
        con = sqlite3.connect("file:" + DB_PATH + "?mode=ro", uri=True, timeout=3)
        con.row_factory = sqlite3.Row
        hp_users = [dict(r) for r in con.execute("select email, name from users where email is not null and email != ''")]
        con.close()
    except Exception as e:
        print("skip: could not read headplane db: " + str(e))
        return
    try:
        existing = {u.get("email") for u in hs_get("/api/v1/user")["users"]}
    except Exception as e:
        print("skip: headscale unreachable: " + str(e))
        return
    for u in hp_users:
        email = u["email"]
        if email in existing:
            continue
        username = email.split("@")[0]
        try:
            hs_post("/api/v1/user", {"username": username, "email": email})
            print("created headscale user " + username + " (" + email + ")")
        except urllib.error.HTTPError as e:
            print("failed to create " + email + ": HTTP " + str(e.code) + " " + e.read().decode()[:200])

if __name__ == "__main__":
    while True:
        sync()
        time.sleep(INTERVAL)
