"""Sending results by email through your own SMTP account (e.g. Gmail with an App Password).

The settings, including the password, live in their own file readable only by root
(/etc/netprobe/email.json, mode 600). The API never returns the password.
In demo mode nothing is sent: each email is written to dev-data/outbox/ as an .eml file.
"""
import json
import os
import re
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage

from . import config
from .sysrun import MOCK

EMAIL_PATH = os.path.join(os.path.dirname(config.SETTINGS_PATH), "email.json")
OUTBOX = os.path.join(os.path.dirname(config.RESULTS_DIR), "outbox")
DEFAULTS = {"server": "smtp.gmail.com", "port": 587, "security": "starttls",   # starttls | ssl | none
            "username": "", "password": "", "from_addr": "", "to_addr": ""}
_lock = threading.Lock()


def load():
    try:
        with open(EMAIL_PATH, encoding="utf-8") as f:
            return {**DEFAULTS, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def public():
    """Settings for the screen: everything except the password."""
    c = load()
    pw = c.pop("password")
    c["has_password"] = bool(pw)
    c["configured"] = bool(c["server"] and c["username"] and pw and c["to_addr"])
    return c


EMAIL_RE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[A-Za-z]{2,}$")


def check_address(addr, what):
    """Catch typos before Gmail does (it just hangs up on a bad address)."""
    addr = (addr or "").strip()
    if addr and not EMAIL_RE.match(addr):
        hint = " - it has a comma where the dot should be" if "," in addr else ""
        raise ValueError(f"{what} '{addr}' isn't a valid email address{hint}")
    return addr


def save(new):
    """Keep the stored password when the form leaves it blank."""
    cur = load()
    c = {k: new.get(k, cur[k]) for k in DEFAULTS}
    c["to_addr"] = check_address(c["to_addr"], "Send results to:")
    c["username"] = check_address(c["username"], "Your email account:")
    c["from_addr"] = check_address(c["from_addr"], "From address:")
    if not new.get("password"):
        c["password"] = cur["password"]
    c["password"] = c["password"].replace(" ", "")     # Google shows App Passwords in groups of 4
    c["port"] = int(c["port"] or 587)
    if c["security"] not in ("starttls", "ssl", "none"):
        c["security"] = "starttls"
    with _lock:
        os.makedirs(os.path.dirname(EMAIL_PATH), exist_ok=True)
        tmp = EMAIL_PATH + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=2)
        os.replace(tmp, EMAIL_PATH)
        try:
            os.chmod(EMAIL_PATH, 0o600)
        except OSError:
            pass
    return public()


def send(subject, body, attachments=(), to=None):
    """attachments: [(filename, text, mimetype 'text/csv')]. Returns the address it went to."""
    c = load()
    to = (to or c["to_addr"]).strip()
    if not (c["server"] and c["username"] and c["password"]):
        raise ValueError("Set up email first: Settings → Email")
    if not to:
        raise ValueError("No address to send to: set one in Settings → Email")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = c["from_addr"] or c["username"]
    msg["To"] = to
    msg.set_content(body)
    for name, text, mime in attachments:
        main, sub = mime.split("/")
        msg.add_attachment(text.encode("utf-8-sig"), maintype=main, subtype=sub, filename=name)

    if MOCK:                                    # demo: write it out instead of sending
        os.makedirs(OUTBOX, exist_ok=True)
        with open(os.path.join(OUTBOX, time.strftime("%Y%m%d-%H%M%S-") + os.urandom(3).hex() + ".eml"), "wb") as f:
            f.write(bytes(msg))
        return to

    ctx = ssl.create_default_context()
    try:
        if c["security"] == "ssl":
            server = smtplib.SMTP_SSL(c["server"], c["port"], timeout=30, context=ctx)
        else:
            server = smtplib.SMTP(c["server"], c["port"], timeout=30)
        with server:
            if c["security"] == "starttls":
                server.starttls(context=ctx)
            server.login(c["username"], c["password"])
            server.send_message(msg)
    except smtplib.SMTPRecipientsRefused:
        raise ValueError(f"The mail server refused the address {to} - check it in Settings → Email")
    except smtplib.SMTPServerDisconnected:
        raise ValueError("The mail server hung up. Check the addresses and the port/security setting "
                         "(Gmail: smtp.gmail.com, 587, STARTTLS)")
    except smtplib.SMTPAuthenticationError:
        raise ValueError("The mail server refused the username or password. "
                         "For Gmail, use an App Password, not your normal password.")
    except (smtplib.SMTPException, OSError) as e:
        raise ValueError(f"Couldn't send: {e}")
    return to
