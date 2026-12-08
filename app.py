"""
Jhon Benedict Piol - Portfolio website (Flask)

Run it:                 python app.py
Admin page:             <your-site-url>/admin
Change admin password:  python app.py --set-password   (or inside /admin > Account)
"""
from __future__ import annotations

import argparse
import getpass
import hmac
import json
import os
import re
import secrets
import socket
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import (Flask, abort, flash, jsonify, make_response, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
UPLOAD_DIR = BASE / "static" / "uploads"
SITE_FILE = DATA_DIR / "site.json"             
DEFAULT_FILE = DATA_DIR / "site.default.json"   
MESSAGES_FILE = DATA_DIR / "messages.json"      
ADMIN_FILE = DATA_DIR / "admin.json"           
SECRET_FILE = DATA_DIR / "secret.key"         

ENV_USER = os.environ.get("ADMIN_USERNAME", "admin")
ENV_PASS = os.environ.get("ADMIN_PASSWORD")   

_lock = threading.RLock()


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, obj) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)  # atomic: a crash can never leave a half-written file

def s(v, n=300) -> str:
    """Single-line trimmed string."""
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()[:n]


def ml(v, n=2000) -> str:
    """Multi-line trimmed string."""
    return str(v if v is not None else "").replace("\r\n", "\n").replace("\r", "\n").strip()[:n]


def obj(v) -> dict:
    return v if isinstance(v, dict) else {}


def lst(v, cap=30) -> list:
    return v[:cap] if isinstance(v, list) else []


def strs(v, cap=30, n=60) -> list:
    return [s(x, n) for x in lst(v, cap) if isinstance(x, (str, int, float)) and s(x, n)]


def level(v) -> int:
    try:
        return max(0, min(100, int(v)))
    except (TypeError, ValueError):
        return 0


EMAIL_RE = re.compile(r"^[^@\s<>\"']+@[^@\s<>\"']+\.[^@\s<>\"']+$")
DOMAIN_RE = re.compile(r"^[\w-]+(\.[\w-]+)+(/\S*)?$")
IMG_RE = re.compile(r"^(images|uploads)/[\w.\-]+$")


def email_ok(v) -> str:
    v = s(v, 120)
    return v if EMAIL_RE.match(v) else ""


def url_ok(v) -> str:
    """Only http(s) links are allowed (blocks javascript: and similar)."""
    v = s(v, 500)
    if not v:
        return ""
    if DOMAIN_RE.match(v):
        v = "https://" + v
    p = urlparse(v)
    return v if p.scheme in ("http", "https") and p.netloc else ""


def img_ok(v) -> str:
    v = s(v, 500)
    if not v or IMG_RE.match(v):
        return v
    return url_ok(v)


def cards(v):
    return [{"title": s(x.get("title"), 120), "text": ml(x.get("text"), 1500)}
            for x in lst(v) if isinstance(x, dict)]


def clean_site(raw) -> dict:
    r = obj(raw)
    brand, home, about, skills, projects, contact = (
        obj(r.get(k)) for k in ("brand", "home", "about", "skills", "projects", "contact"))
    return {
        "brand": {"main": s(brand.get("main"), 40), "accent": s(brand.get("accent"), 40)},
        "name": s(r.get("name"), 80),
        "tagline": ml(r.get("tagline"), 400),
        "photo": img_ok(r.get("photo")),
        "home": {"eyebrow": s(home.get("eyebrow"), 60)},
        "about": {
            "eyebrow": s(about.get("eyebrow"), 60),
            "title": s(about.get("title"), 160),
            "cards": cards(about.get("cards")),
        },
        "skills": {
            "eyebrow": s(skills.get("eyebrow"), 60),
            "title": s(skills.get("title"), 160),
            "t1": s(skills.get("t1"), 60), "t2": s(skills.get("t2"), 60), "t3": s(skills.get("t3"), 60),
            "technical": [{"name": s(x.get("name"), 60), "label": s(x.get("label"), 40),
                           "level": level(x.get("level"))}
                          for x in lst(skills.get("technical")) if isinstance(x, dict)],
            "software": strs(skills.get("software")),
            "soft": strs(skills.get("soft")),
        },
        "projects": {
            "eyebrow": s(projects.get("eyebrow"), 60),
            "title": s(projects.get("title"), 160),
            "achTitle": s(projects.get("achTitle"), 120),
            "list": [{"title": s(x.get("title"), 120), "desc": ml(x.get("desc"), 800),
                      "tags": strs(x.get("tags"), 12, 30),
                      "url": url_ok(x.get("url")), "image": img_ok(x.get("image"))}
                     for x in lst(projects.get("list")) if isinstance(x, dict)],
            "achievements": cards(projects.get("achievements")),
        },
        "contact": {
            "eyebrow": s(contact.get("eyebrow"), 60),
            "title": s(contact.get("title"), 160),
            "lead": ml(contact.get("lead"), 600),
            "email": email_ok(contact.get("email")),
            "links": [{"label": s(x.get("label"), 40), "url": url_ok(x.get("url"))}
                      for x in lst(contact.get("links"), 12) if isinstance(x, dict)],
        },
        "footer": s(r.get("footer"), 200),
    }


def get_site() -> dict:
    with _lock:
        return clean_site(read_json(SITE_FILE, read_json(DEFAULT_FILE, {})))


def save_site(data: dict) -> None:
    with _lock:
        write_json(SITE_FILE, data)

def same(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def set_password(pw: str, username: str = "admin") -> None:
    with _lock:
        write_json(ADMIN_FILE, {"username": username, "password_hash": generate_password_hash(pw)})


def verify_login(user: str, pw: str) -> bool:
    if ENV_PASS:
        return same(user, ENV_USER) and same(pw, ENV_PASS)
    rec = read_json(ADMIN_FILE, {})
    pw_hash = rec.get("password_hash", "")
    ok_pw = check_password_hash(pw_hash, pw) if pw_hash else False
    return same(user, rec.get("username", "admin")) and ok_pw


NEW_ADMIN_PASSWORD = None 


def init_storage() -> None:
    """Create folders/files on first run."""
    global NEW_ADMIN_PASSWORD
    DATA_DIR.mkdir(exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    if not SITE_FILE.exists():
        save_site(clean_site(read_json(DEFAULT_FILE, {})))
    if not MESSAGES_FILE.exists():
        write_json(MESSAGES_FILE, [])
    if not ENV_PASS and not ADMIN_FILE.exists():
        NEW_ADMIN_PASSWORD = secrets.token_urlsafe(9)
        set_password(NEW_ADMIN_PASSWORD)
    if not SECRET_FILE.exists():
        SECRET_FILE.write_text(secrets.token_hex(32), encoding="utf-8")


init_storage()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or SECRET_FILE.read_text(encoding="utf-8").strip(),
    MAX_CONTENT_LENGTH=6 * 1024 * 1024,         
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    JSON_AS_ASCII=False,
)

PAGES = [("home", "Home"), ("about", "About"), ("skills", "Skills"),
         ("projects", "Projects"), ("contact", "Contact")]


@app.context_processor
def inject():
    return {"site": get_site(), "pages": PAGES, "csrf_token": csrf_token}


@app.template_filter("asset")
def asset(path):
    if not path:
        return ""
    if path.startswith(("http://", "https://")):
        return path
    return url_for("static", filename=path)


@app.template_filter("nice_time")
def nice_time(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%b %d, %Y · %I:%M %p")
    except (TypeError, ValueError):
        return iso or ""


@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' https: http: data:; style-src 'self'; "
        "script-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
    if request.path.startswith("/admin"):
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resp

def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def check_csrf() -> None:
    expected = session.get("csrf")
    header = request.headers.get("X-CSRF-Token")
    sent = header or request.form.get("csrf_token") or ""
    if not expected or not same(sent, expected):
        if header is not None:
            abort(make_response(jsonify(error="Security token expired - refresh the page."), 400))
        abort(400, "Security token missing or expired. Go back, refresh and try again.")


def admin_required(view):
    @wraps(view)
    def wrapper(*a, **kw):
        if not session.get("admin"):
            if request.headers.get("X-CSRF-Token") is not None:
                return jsonify(error="Your session expired - log in again."), 401
            return redirect(url_for("admin"))
        return view(*a, **kw)
    return wrapper


_fails: dict[str, dict] = {}


def locked(ip: str) -> bool:
    return _fails.get(ip, {}).get("until", 0) > time.time()


def register_fail(ip: str) -> None:
    rec = _fails.setdefault(ip, {"n": 0, "until": 0})
    rec["n"] += 1
    if rec["n"] >= 5:                       # 5 wrong tries -> 5 minute lock
        rec["until"], rec["n"] = time.time() + 300, 0

@app.get("/")
def home():
    return render_template("index.html", page="home", page_title="Home")


@app.get("/about")
def about():
    return render_template("about.html", page="about", page_title="About")


@app.get("/skills")
def skills():
    return render_template("skills.html", page="skills", page_title="Skills")


@app.get("/projects")
def projects():
    return render_template("projects.html", page="projects", page_title="Projects")


@app.get("/contact")
def contact():
    return render_template("contact.html", page="contact", page_title="Contact")

@app.get("/index.html")
@app.get("/about.html")
@app.get("/skills.html")
@app.get("/projects.html")
@app.get("/contact.html")
def legacy():
    name = request.path.strip("/").replace(".html", "")
    return redirect(url_for("home" if name == "index" else name), 301)


_last_msg: dict[str, float] = {}


@app.post("/contact")
def contact_post():
    check_csrf()
    back = url_for("contact") + "#sent"
    if request.form.get("website"):                
        return redirect(back)
    name, email, text = s(request.form.get("name"), 80), email_ok(request.form.get("email")), ml(request.form.get("message"), 3000)
    if not (name and email and text):
        flash("Please fill in your name, a valid email and a message.", "error")
        return redirect(back)
    ip = request.remote_addr or "?"
    if time.time() - _last_msg.get(ip, 0) < 30:
        flash("Please wait a few seconds before sending another message.", "error")
        return redirect(back)
    _last_msg[ip] = time.time()
    with _lock:
        msgs = read_json(MESSAGES_FILE, [])
        msgs.insert(0, {"id": uuid.uuid4().hex, "name": name, "email": email, "message": text,
                        "time": datetime.now().astimezone().isoformat(timespec="seconds")})
        write_json(MESSAGES_FILE, msgs[:500])
    flash("Thank you! Your message was sent - I'll reply as soon as I can.", "ok")
    return redirect(back)


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html", page="", page_title="Not found"), 404


@app.errorhandler(413)
def too_big(_):
    if request.path.startswith("/admin"):
        return jsonify(error="That file is too big (max 6 MB)."), 413
    return "File too large", 413

@app.get("/admin", strict_slashes=False)
def admin():
    if not session.get("admin"):
        return render_template("admin_login.html")
    return render_template("admin.html", messages=read_json(MESSAGES_FILE, []),
                           env_password=bool(ENV_PASS), admin_user=ENV_USER if ENV_PASS else read_json(ADMIN_FILE, {}).get("username", "admin"))


@app.post("/admin/login")
def admin_login():
    check_csrf()
    ip = request.remote_addr or "?"
    if locked(ip):
        flash("Too many wrong attempts. Try again in a few minutes.", "error")
        return redirect(url_for("admin"))
    if verify_login(request.form.get("username", "").strip(), request.form.get("password", "")):
        _fails.pop(ip, None)
        session.clear()                    
        session["admin"] = True
        session.permanent = True
        csrf_token()
        return redirect(url_for("admin"))
    register_fail(ip)
    time.sleep(0.6)
    flash("Wrong username or password.", "error")
    return redirect(url_for("admin"))


@app.post("/admin/logout")
@admin_required
def admin_logout():
    check_csrf()
    session.clear()
    return redirect(url_for("admin"))


@app.post("/admin/save")
@admin_required
def admin_save():
    check_csrf()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Nothing to save."), 400
    cleaned = clean_site(payload)
    save_site(cleaned)
    return jsonify(ok=True, site=cleaned)


def sniff_image(head: bytes):
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"GIF8":
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


@app.post("/admin/upload")
@admin_required
def admin_upload():
    check_csrf()
    f = request.files.get("file")
    if not f:
        return jsonify(error="No file received."), 400
    data = f.read()
    ext = sniff_image(data[:16])             
    if not ext:
        return jsonify(error="Please choose a JPG, PNG, GIF or WebP image."), 400
    name = f"{uuid.uuid4().hex[:16]}.{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return jsonify(ok=True, path=f"uploads/{name}")


@app.post("/admin/messages/<mid>/delete")
@admin_required
def admin_delete_message(mid):
    check_csrf()
    with _lock:
        msgs = read_json(MESSAGES_FILE, [])
        write_json(MESSAGES_FILE, [m for m in msgs if m.get("id") != mid])
    return jsonify(ok=True)


@app.post("/admin/password")
@admin_required
def admin_password():
    check_csrf()
    back = url_for("admin") + "#account"
    if ENV_PASS:
        flash("The password is set by the ADMIN_PASSWORD environment variable - change it there.", "error")
        return redirect(back)
    current, new, again = (request.form.get(k, "") for k in ("current", "new", "again"))
    if not verify_login(read_json(ADMIN_FILE, {}).get("username", "admin"), current):
        flash("Your current password is wrong.", "error")
    elif len(new) < 8:
        flash("The new password must be at least 8 characters.", "error")
    elif new != again:
        flash("The two new passwords don't match.", "error")
    else:
        set_password(new, read_json(ADMIN_FILE, {}).get("username", "admin"))
        flash("Password changed.", "ok")
    return redirect(back)

def lan_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def print_qr(url: str) -> None:
    try:
        import qrcode
    except ImportError:
        print("  (QR code skipped - run: pip install qrcode)\n")
        return
    qr = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    m, q = qr.get_matrix(), 2                    
    w = len(m) + 2 * q
    grid = [[False] * w for _ in range(q)] + [[False] * q + row + [False] * q for row in m] + [[False] * w for _ in range(q)]
    if len(grid) % 2:
        grid.append([False] * w)
    if os.name == "nt":
        os.system("")                            
    out = []
    for a, b in zip(grid[::2], grid[1::2]):
        # black/white blocks, so phones can scan it on dark or light terminals
        out.append("  " + "".join(f"\x1b[38;5;{16 if x else 231}m\x1b[48;5;{16 if y else 231}m▀" for x, y in zip(a, b)) + "\x1b[0m")
    try:
        print("\n".join(out) + "\n")
    except UnicodeEncodeError:
        print("\n".join("  " + "".join("  " if c else "██" for c in row) for row in grid) + "\n")


def banner(host: str, port: int) -> None:
    ip = lan_ip() if host in ("0.0.0.0", "::") else host
    site_url, admin_url = f"http://{ip}:{port}", f"http://{ip}:{port}/admin"
    print("\n  Portfolio is running!\n")
    print(f"  This computer : http://127.0.0.1:{port}")
    print(f"  Same Wi-Fi    : {site_url}   <- scan the QR below with your phone")
    print(f"  Admin page    : {admin_url}\n")
    if NEW_ADMIN_PASSWORD:
        print("  ┌─ FIRST-TIME ADMIN LOGIN (shown only once) ─────────")
        print(f"  │  Username: admin")
        print(f"  │  Password: {NEW_ADMIN_PASSWORD}")
        print("  │  Change it in /admin > Account, or: python app.py --set-password")
        print("  └─────────────────────────────────────────────────────\n")
    print("  Press CTRL+C to stop.\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run the portfolio website")
    ap.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"), help="0.0.0.0 = reachable from your phone (default)")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 5000)))
    ap.add_argument("--set-password", action="store_true", help="set a new admin password and exit")
    args = ap.parse_args()

    if args.set_password:
        pw = getpass.getpass("New admin password (min 8 characters): ")
        if len(pw) < 8 or pw != getpass.getpass("Type it again: "):
            sys.exit("Passwords don't match or are too short - nothing changed.")
        set_password(pw)
        sys.exit("Admin password updated.")

    banner(args.host, args.port)
    app.run(host=args.host, port=args.port, debug=False)
