import base64
import hashlib
import http.cookiejar
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_STEPS = 15
SCOPE = "openid profile email offline_access"
ERROR_MARKERS = [
    "invalid_client",
    "invalid_request",
    "The redirect URI",
    "does not match any of the",
    "Client is not allowed",
    "Request has been denied",
]
AUTHORITY_PATH = "/application/o/vaultwarden/"
EXECUTOR_PATH = "/api/v3/flows/executor/"
TOKEN_SCOPE = "api offline_access"


def load_env(path):
    raw = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        raw[key.strip()] = value.strip().strip('"').strip("'")
    for _ in range(5):
        for key, value in list(raw.items()):
            raw[key] = re.sub(r"\$\{(\w+)\}", lambda m: raw.get(m.group(1), m.group(0)), value)
    return raw


def b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def renest(url):
    """Nest the upstream query string of a flow executor url into a single `query` parameter.

    Authentik stores the query of whoever started the flow in `request.GET["query"]` and uses
    it to build the next url when the plan changes, which merges the nested value with the
    outer parameters. Flattening and re-nesting every executor url keeps the upstream
    parameters, and with them the `next` the flow returns to when it is done.
    """
    parts = urllib.parse.urlparse(url)
    if EXECUTOR_PATH not in parts.path:
        return url
    outer = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
    merged = {}
    for inner in outer.pop("query", []):
        merged.update(dict(urllib.parse.parse_qsl(inner, keep_blank_values=True)))
    for key, value in outer.items():
        merged[key] = value[-1]
    return urllib.parse.urlunparse(parts._replace(query="query=" + urllib.parse.urlencode(merged)))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Flow:
    def __init__(self, domain, issuer_domain, ca):
        self.domain = domain
        self.issuer_domain = issuer_domain
        context = ssl.create_default_context(cafile=ca)
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            NoRedirect(),
            urllib.request.HTTPSHandler(context=context),
            urllib.request.HTTPCookieProcessor(self.jar),
        )

    def get(self, url, data=None, headers=None):
        request = urllib.request.Request(url, data=data, headers=headers or {})
        try:
            with self.opener.open(request, timeout=30) as response:
                return response.status, response.headers, response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, exc.read().decode("utf-8", "replace")

    def discovery(self):
        self.authority = f"https://{self.issuer_domain}{AUTHORITY_PATH}"
        status, headers, body = self.get(f"{self.authority}.well-known/openid-configuration")
        if status != 200:
            print(f"error: the discovery document returned HTTP {status}: {body[:200]}")
            return False
        try:
            document = json.loads(body)
        except json.JSONDecodeError:
            print(f"error: the discovery document is not json: {body[:200]}")
            return False
        if document.get("issuer") != self.authority:
            print(f"error: issuer is {document.get('issuer')!r}, vaultwarden compares SSO_AUTHORITY with it as a string, expected {self.authority!r}")
            return False
        self.authorize_endpoint = document.get("authorization_endpoint", "")
        if not self.authorize_endpoint.startswith(f"https://{self.issuer_domain}/"):
            print(f"error: authorization_endpoint {self.authorize_endpoint!r} is not on the authentik domain")
            return False
        print(f"ok: discovery document issued by {document['issuer']}")
        return True

    def start(self):
        self.verifier = b64(os.urandom(32))
        challenge = b64(hashlib.sha256(self.verifier.encode()).digest())
        self.state = b64(str(uuid.uuid4()).encode())
        query = urllib.parse.urlencode({
            "client_id": "web",
            "redirect_uri": f"https://{self.domain}",
            "response_type": "code",
            "scope": SCOPE,
            "state": self.state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        })
        status, headers, body = self.get(f"https://{self.domain}/identity/connect/authorize?{query}")
        if status in (301, 302, 303, 307, 308):
            location = headers.get("Location", "")
            if not location.startswith(self.authorize_endpoint):
                print(f"error: vaultwarden sent the browser to {location[:200]}, expected {self.authorize_endpoint}")
                return False
            print(f"ok: vaultwarden handed over to {location.split('?')[0]}")
            self.authorize_url = location
            self.url = location
            return True
        print(f"error: /identity/connect/authorize returned HTTP {status}: {body[:200]}")
        return False

    def walk(self, limit):
        for _ in range(limit):
            status, headers, body = self.get(self.url)
            if status in (301, 302, 303, 307, 308):
                self.url = urllib.parse.urljoin(self.url, headers.get("Location", ""))
                continue
            for marker in ERROR_MARKERS:
                if marker.lower() in body.lower():
                    print(f"error: authentik refused the authorization request ({marker}) at {self.url}")
                    return False
            return True, body
        print("error: too many redirects, the flow never settled")
        return False

    def login(self, user, password):
        match = re.search(r"/if/flow/([^/?]+)/", self.url)
        if not match:
            print(f"error: no authentik flow in {self.url[:120]}")
            return False
        query = urllib.parse.urlparse(self.url).query
        url = renest(f"https://{self.issuer_domain}{EXECUTOR_PATH}{match.group(1)}/?{query}")
        headers = {"Accept": "application/json", "X-Requested-With": "XMLHttpRequest"}
        payload = None
        for _ in range(MAX_STEPS):
            data = None
            if payload is not None:
                headers["Content-Type"] = "application/json"
                data = json.dumps(payload).encode()
            status, response_headers, body = self.get(url, data=data, headers=headers)
            if status in (301, 302, 303, 307, 308):
                url = renest(urllib.parse.urljoin(url, response_headers.get("Location", "")))
                payload = None
                continue
            if status != 200:
                print(f"error: the flow executor returned HTTP {status}: {body[:200]}")
                return False
            stage = json.loads(body)
            errors = json.dumps(stage.get("response_errors", {}))
            for marker in ERROR_MARKERS:
                if marker.lower() in errors.lower():
                    print(f"error: authentik refused the login ({marker}): {errors[:200]}")
                    return False
            component = stage.get("component", "")
            if component == "xak-flow-redirect":
                if stage.get("final_redirect"):
                    break
                url = renest(urllib.parse.urljoin(f"https://{self.issuer_domain}/", stage.get("to", "")))
                payload = None
            elif component == "ak-stage-identification":
                payload = {"uid_field": user}
            elif component in ("ak-stage-password", "ak-stage-user-login"):
                payload = {"password": password}
            else:
                print(f"error: unexpected stage {component}, the script cannot fill it")
                return False
        else:
            print("error: the authentik flow did not finish in time")
            return False
        return self.finish()

    def finish(self):
        url = self.authorize_url
        self.code = ""
        for _ in range(MAX_STEPS):
            status, headers, body = self.get(url)
            if status not in (301, 302, 303, 307, 308):
                break
            url = urllib.parse.urljoin(url, headers.get("Location", ""))
            code = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query)).get("code", "")
            if code:
                self.code = code
        else:
            print("error: the callback never settled")
            return False
        for marker in ERROR_MARKERS:
            if marker.lower() in body.lower():
                print(f"error: authentik refused the authorization request ({marker}) at {url}")
                print("hint: the account is expected to be a member of the vaultwarden group or an authentik superuser")
                return False
        if not self.code:
            print(f"error: vaultwarden never received an authorization code, the browser ended at {url.split('?')[0]}")
            print("hint: the account is expected to be a member of the vaultwarden group or an authentik superuser")
            return False
        return True

    def token(self):
        payload = urllib.parse.urlencode({
            "grant_type": "authorization_code",
            "client_id": "web",
            "redirect_uri": f"https://{self.domain}",
            "code": self.code,
            "code_verifier": self.verifier,
            "scope": TOKEN_SCOPE,
            "deviceType": "9",
            "deviceIdentifier": str(uuid.uuid4()),
            "deviceName": "check-sso",
            "deviceModel": "check-sso",
        }).encode()
        status, headers, body = self.get(
            f"https://{self.domain}/identity/connect/token",
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
        )
        if status != 200:
            print(f"error: the token endpoint returned HTTP {status}: {body[:200]}")
            return False
        token = json.loads(body)
        for claim in ("access_token", "Key", "token"):
            if claim in token:
                print(f"ok: token exchange succeeded, vaultwarden returned {claim}")
                return True
        print(f"error: the token response has no access token: {sorted(token)}")
        return False


def main():
    env = load_env(os.path.join(ROOT, ".env"))
    if not env:
        print("error: no .env found, run scripts/render.sh first")
        return 1
    ca = os.environ.get("CA_FILE") or os.path.join(ROOT, "volumes", "caddy-data", "caddy", "pki", "authorities", "local", "root.crt")
    if not os.path.exists(ca):
        print(f"error: ca certificate not found: {ca}")
        return 1
    flow = Flow(env.get("vaultwarden__domain", ""), env.get("authentik__domain", ""), ca)
    if not flow.discovery():
        return 1
    if not flow.start():
        return 1
    result = flow.walk(MAX_STEPS)
    if result is False:
        return 1
    if "ak-flow-executor" not in result[1]:
        print(f"error: the authentik page at {flow.url} is not a flow executor")
        return 1
    print(f"ok: authentik started the login flow at {flow.url.split('?')[0]}")

    user = os.environ.get("AK_USER") or env.get("authentik__bootstrap_email", "")
    password = os.environ.get("AK_PASS") or env.get("authentik__bootstrap_password", "")
    if not user or not password:
        print("skip: no authentik credentials, set AK_USER and AK_PASS or authentik__bootstrap_email and authentik__bootstrap_password in .env")
        return 0
    if not flow.login(user, password):
        return 1
    return 0 if flow.token() else 1


if __name__ == "__main__":
    sys.exit(main())
