"""Sign-in tests against the Keycloak and mail catcher that Compose starts.

They sign up and sign in the way a browser would. Use a throwaway Keycloak: they
leave test accounts behind.
"""

import base64
import hashlib
import hmac
import os
import re
import secrets
import struct
import time
from html.parser import HTMLParser
from http.cookiejar import CookieJar, DefaultCookiePolicy
from urllib.parse import parse_qs, urlsplit

import httpx2 as httpx
import jwt
import pytest

KEYCLOAK = os.environ.get("KEYCLOAK_URL") or (
    f"http://localhost:{os.environ.get('KEYCLOAK_PORT') or 8180}"
)
MAILPIT = f"http://localhost:{os.environ.get('MAILPIT_PORT') or 8025}"
CLIENT_SECRET = os.environ.get("KEYCLOAK_CLIENT_SECRET")

ISSUER = f"{KEYCLOAK}/realms/cybersecurity-advisor"
OIDC = f"{ISSUER}/protocol/openid-connect"
CLIENT = "cybersecurity-advisor-web"
AUDIENCE = "cybersecurity-advisor-api"
WEBSITE = (os.environ.get("WEBSITE_URL") or "http://localhost:3100") + "/"
MAIL_FROM = os.environ.get("KEYCLOAK_SMTP_FROM") or "no-reply@cybersecurity-advisor.example"
CALLBACK = f"{WEBSITE}api/auth/callback/keycloak"


@pytest.fixture(autouse=True, scope="module")
def keycloak():
    if not CLIENT_SECRET:
        message = "KEYCLOAK_CLIENT_SECRET is not set"
        # In CI a skip would hide that nothing was tested.
        pytest.fail(message) if os.environ.get("CI") else pytest.skip(message)


class Forms(HTMLParser):
    """Collects each form's address and its input names and values."""

    def __init__(self, html: str):
        super().__init__()
        self.found = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.found.append((attrs.get("action"), {}))
        elif tag == "input" and self.found and attrs.get("name"):
            self.found[-1][1][attrs["name"]] = attrs.get("value") or ""


class Browser:
    """Keeps cookies and follows redirects, but stops at the website, which isn't running."""

    def __init__(self):
        # Browsers send Secure cookies to http://localhost. Python needs telling.
        policy = DefaultCookiePolicy(secure_protocols=("http", "https"))
        self.client = httpx.Client(cookies=CookieJar(policy), timeout=30)

    def _follow(self, response):
        while response.is_redirect:
            address = str(response.next_request.url)
            if address.startswith(WEBSITE):
                self.page, self.arrived = None, address
                return self
            response = self.client.get(address)
        self.page, self.arrived, self.status = response.text, None, response.status_code
        return self

    def open(self, address, **params):
        return self._follow(self.client.get(address, params=params or None))

    def submit(self, **values):
        address, fields = Forms(self.page).found[0]
        return self._follow(self.client.post(address, data=fields | values))

    def start(self, **changes):
        """Ask to sign in as the website does. A value of None leaves that part out."""
        self.verifier = secrets.token_urlsafe(48)
        digest = hashlib.sha256(self.verifier.encode()).digest()
        params = {
            "client_id": CLIENT,
            "redirect_uri": CALLBACK,
            "response_type": "code",
            "scope": "openid profile email",
            "state": "some-state",
            "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
            "code_challenge_method": "S256",
        } | changes
        return self.open(f"{OIDC}/auth", **{k: v for k, v in params.items() if v is not None})

    def returned(self) -> dict[str, str]:
        assert self.arrived and self.arrived.split("?")[0] == CALLBACK, self.page
        return {k: v[0] for k, v in parse_qs(urlsplit(self.arrived).query).items()}


def token_request(**data):
    data = {"client_id": CLIENT, "client_secret": CLIENT_SECRET} | data
    return httpx.post(f"{OIDC}/token", data=data)


def exchange(browser, **changes):
    return token_request(
        **{
            "grant_type": "authorization_code",
            "code": browser.returned()["code"],
            "redirect_uri": CALLBACK,
            "code_verifier": browser.verifier,
        }
        | changes
    )


def emailed_link(address: str, subject: str) -> str:
    for _ in range(40):
        found = httpx.get(f"{MAILPIT}/api/v1/search", params={"query": f'to:"{address}"'}).json()
        for message in found["messages"]:
            if subject in message["Subject"]:
                assert message["From"]["Address"] == MAIL_FROM
                text = httpx.get(f"{MAILPIT}/api/v1/message/{message['ID']}").json()["Text"]
                return re.search(re.escape(ISSUER) + r"\S+", text)[0]
        time.sleep(0.25)
    pytest.fail(f"no email about {subject!r}")


class Account:
    def __init__(self):
        self.email = f"owner-{secrets.token_hex(6)}@example.com"
        self.password = secrets.token_urlsafe(24)

    def sign_up(self) -> Browser:
        """Keycloak asks for a password only after the address is confirmed."""
        browser = Browser().start(prompt="create")
        assert "lastName" not in browser.page
        browser.submit(email=self.email, firstName="Sam Owner")
        browser.open(emailed_link(self.email, "Verify email"))
        return self.choose_password(browser, self.password)

    def choose_password(self, browser, password) -> Browser:
        return browser.submit(**{"password-new": password, "password-confirm": password})

    def sign_in(self, browser=None, password=None, **start) -> Browser:
        browser = (browser or Browser()).start(**start)
        return browser.submit(username=self.email, password=password or self.password)


@pytest.fixture(scope="module")
def account():
    account = Account()
    account.sign_up()
    return account


def one_time_code(secret: str, moment: float) -> str:
    digest = hmac.digest(secret.encode(), struct.pack(">Q", int(moment) // 30), "sha1")
    offset = digest[-1] & 15
    return str((struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 10**6).zfill(6)


@pytest.mark.parametrize("host", [urlsplit(KEYCLOAK).netloc, "keycloak:8080"])
def test_issuer_is_the_same_from_outside_and_inside_compose(host):
    address = f"{ISSUER}/.well-known/openid-configuration"
    found = httpx.get(address, headers={"Host": host}).json()
    assert found["issuer"] == ISSUER
    assert found["authorization_endpoint"].startswith(ISSUER)
    assert found["jwks_uri"].startswith(f"http://{host}/")


def test_sign_up_and_sign_in_give_a_token_for_the_api():
    account = Account()
    browser = account.sign_up()
    assert "code" in browser.returned()

    browser = account.sign_in()
    assert browser.returned()["state"] == "some-state"
    reply = exchange(browser)
    assert reply.status_code == 200, reply.text
    tokens = reply.json()

    key = jwt.PyJWKClient(f"{OIDC}/certs").get_signing_key_from_jwt(tokens["access_token"])
    claims = jwt.decode(
        tokens["access_token"], key.key, algorithms=["RS256"], audience=AUDIENCE, issuer=ISSUER
    )
    assert claims["aud"] == AUDIENCE
    assert claims["azp"] == CLIENT
    assert claims["email"] == account.email
    assert claims["exp"] - claims["iat"] == 300
    assert "realm_access" not in claims and "resource_access" not in claims

    # A code works once.
    assert exchange(browser).json()["error"] == "invalid_grant"

    signed_out = {"id_token_hint": tokens["id_token"]}
    wrong = browser.open(f"{OIDC}/logout", post_logout_redirect_uri=CALLBACK, **signed_out)
    assert wrong.arrived is None and wrong.status == 400
    browser.open(f"{OIDC}/logout", post_logout_redirect_uri=WEBSITE, **signed_out)
    assert browser.arrived == WEBSITE
    refreshed = token_request(grant_type="refresh_token", refresh_token=tokens["refresh_token"])
    assert refreshed.json()["error"] == "invalid_grant"


def test_weak_passwords_are_refused():
    account = Account()
    browser = Browser().start(prompt="create")
    browser.submit(email=account.email, firstName="Sam Owner")
    browser.open(emailed_link(account.email, "Verify email"))
    for weak in ("fourteen-chars", "PasswordPassword", account.email):
        account.choose_password(browser, weak)
        assert browser.arrived is None and "Invalid password" in browser.page, weak


@pytest.mark.parametrize(
    "changes",
    [
        {"code_challenge": None, "code_challenge_method": None},
        {"code_challenge_method": "plain"},
        {"response_type": "token"},
        {"response_type": "id_token token", "nonce": "n"},
    ],
    ids=["no PKCE", "plain PKCE", "implicit", "implicit with ID token"],
)
def test_unsafe_sign_in_requests_are_refused(changes):
    browser = Browser().start(**changes)
    if browser.arrived:
        assert "error=" in browser.arrived and "code=" not in browser.arrived
    else:
        assert browser.status == 400


@pytest.mark.parametrize(
    "address",
    [
        f"{CALLBACK}/more",
        f"{CALLBACK}?next=/",
        WEBSITE,
        "http://localhost:3101/api/auth/callback/keycloak",
        "http://127.0.0.1:3100/api/auth/callback/keycloak",
        "https://attacker.example/",
    ],
)
def test_other_redirect_addresses_are_refused(address):
    browser = Browser().start(redirect_uri=address)
    assert browser.arrived is None and browser.status == 400
    assert "Invalid parameter: redirect_uri" in browser.page


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"code_verifier": "x" * 64}, "invalid_grant"),
        ({"code_verifier": ""}, "invalid_grant"),
        ({"client_secret": "wrong"}, "unauthorized_client"),
    ],
    ids=["wrong verifier", "no verifier", "wrong client secret"],
)
def test_a_stolen_code_is_useless(account, changes, error):
    assert exchange(account.sign_in(), **changes).json()["error"] == error


def test_other_ways_in_are_closed(account):
    login = {"username": account.email, "password": account.password}
    for client in ({}, {"client_id": "admin-cli", "client_secret": ""}):
        reply = token_request(grant_type="password", **login, **client)
        assert reply.status_code in (400, 401) and "access_token" not in reply.text
    assert "access_token" not in token_request(grant_type="client_credentials").text

    new_client = {"redirect_uris": ["https://attacker.example/"]}
    reply = httpx.post(f"{ISSUER}/clients-registrations/openid-connect", json=new_client)
    assert reply.status_code == 403
    assert httpx.get(f"{KEYCLOAK}/admin/master/console/").status_code == 404


def test_password_reset_keeps_the_second_step():
    account = Account()
    browser = account.sign_up()
    browser.start(kc_action="CONFIGURE_TOTP")
    if "totpSecret" not in browser.page:  # asks for the password again first
        browser.submit(password=account.password)
    secret = Forms(browser.page).found[0][1]["totpSecret"]
    now = time.time()
    browser.submit(totp=one_time_code(secret, now), userLabel="phone")
    assert browser.returned()["kc_action_status"] == "success"

    browser = Browser().start()
    browser.open(f"{ISSUER}/login-actions/reset-credentials", client_id=CLIENT)
    browser.submit(username=account.email)
    browser.open(emailed_link(account.email, "Reset password"))
    account.password = secrets.token_urlsafe(24)
    account.choose_password(browser, account.password)
    assert browser.arrived is None, "a reset link alone must not sign anyone in"

    browser = account.sign_in()
    assert browser.arrived is None and 'name="otp"' in browser.page
    # A code can't be used twice, so take the next one. Keycloak allows for a fast clock.
    browser.submit(otp=one_time_code(secret, now + 30))
    assert "code" in browser.returned()


def test_people_can_delete_their_account():
    account = Account()
    browser = account.sign_up()
    account.sign_in()
    browser.start(kc_action="delete_account")
    if 'name="password"' in browser.page:  # asks for the password again first
        browser.submit(password=account.password)
    browser.submit()
    browser = account.sign_in()
    assert browser.arrived is None and "Invalid username or password" in browser.page


def test_repeated_wrong_passwords_lock_the_account_for_a_while():
    account = Account()
    account.sign_up()
    assert "code" in account.sign_in().returned()
    for _ in range(10):
        assert account.sign_in(password="wrong").arrived is None
    # The right password now fails too, with the same message.
    browser = account.sign_in()
    assert browser.arrived is None and "Invalid username or password" in browser.page
