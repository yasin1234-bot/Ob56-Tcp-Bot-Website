import os, re, json, hmac, signal, secrets, shutil, subprocess, sys, threading, time, atexit, glob
from collections import deque
from flask import Flask, request, session, jsonify, redirect, render_template
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "users")
os.makedirs(DATA, exist_ok=True)
REGIONS = ["BD", "IND", "PK", "SG", "ID", "TH", "VN", "ME", "BR", "US", "TW", "CIS", "EU", "SAC", "LK"]

def secret():
    p = os.path.join(DATA, ".secret")
    if not os.path.exists(p):
        with open(p, "w") as f: f.write(secrets.token_hex(32))
    with open(p) as f: return f.read()

def secret_file(name, make):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        with open(p, "w") as f: f.write(make())
    with open(p) as f: return f.read().strip()

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD") or "YASIN•2027"
SITE = os.path.join(DATA, ".site.json")

def site():
    try:
        with open(SITE) as f: d = json.load(f)
    except (OSError, ValueError): d = {"off": False, "message": "", "until": 0, "epoch": 0}
    if d["off"] and d["until"] and time.time() >= d["until"]: d["off"] = False
    return d

def public_site():
    d = site()
    left = max(0, int(d["until"] - time.time())) if d["off"] and d["until"] else 0
    return {"off": d["off"], "message": d["message"], "left": left}

def current():
    return session.get("user") if session.get("ep") == site()["epoch"] else None

app = Flask(__name__)
app.secret_key = secret()
app.config.update(SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_HTTPONLY=True)
procs, logs, fails, lock = {}, {}, {}, threading.Lock()

def udir(u): return os.path.join(DATA, u)
def path(u, n): return os.path.join(udir(u), n)
def load(u, n="config.json"):
    try:
        with open(path(u, n)) as f: return json.load(f)
    except (OSError, ValueError): return {}
def save(u, n, d):
    with open(path(u, n), "w") as f: json.dump(d, f)
def running(u): return u in procs and procs[u].poll() is None

def reader(p, box):
    for line in p.stdout:
        line = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", line).strip()
        if line: box.append(line[:300])
    box.append(f"Bot stopped (code {p.wait()})")

def stop(u):
    if not running(u): return
    p = procs[u]
    try:
        os.killpg(p.pid, signal.SIGTERM); p.wait(5)
    except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL)
    except (AttributeError, ProcessLookupError): p.kill()

atexit.register(lambda: [stop(u) for u in list(procs)])

def start(u):
    c = load(u)
    if not c: return "Save your settings first"
    stop(u)
    # each user gets a private copy of the bot's data files
    for f in glob.glob(os.path.join(BASE, "*.json")) + glob.glob(os.path.join(BASE, "*.mp3")):
        if os.path.basename(f) != "config.json" and not os.path.exists(path(u, os.path.basename(f))):
            shutil.copy(f, udir(u))
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8",
           "BOT_UID": c["uid"], "BOT_PASSWORD": c["password"], "ADMIN_UID": c["admin"],
           "GUILD_ID": c["guild"], "REGION_PREF": c["region"]}
    p = procs[u] = subprocess.Popen([sys.executable, os.path.join(BASE, "main.py")], cwd=udir(u),
        env=env, text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, start_new_session=True,
        stdin=subprocess.PIPE if c.get("join") else subprocess.DEVNULL)
    if c.get("join"):
        p.stdin.write("Y\n"); p.stdin.close()
    logs[u] = deque(maxlen=200)
    threading.Thread(target=reader, args=(p, logs[u]), daemon=True).start()
    return "Bot is starting"

def bot_ids(u):
    d = os.path.join(udir(u), "bots")
    if os.path.isfile(path(u, "config.json")):  # move the old single bot into the list
        old = load(u)
        if old.get("uid", "").isdigit():
            os.makedirs(udir(f"{u}/bots/{old['uid']}"), exist_ok=True)
            os.replace(path(u, "config.json"), path(f"{u}/bots/{old['uid']}", "config.json"))
    return sorted(os.listdir(d)) if os.path.isdir(d) else []

def page(error=""):
    u = current()
    return render_template("index.html", site=public_site(), user=u, error=error, c=load(u) if u else {},
        regions=REGIONS, csrf=session.get("csrf"))

@app.get("/")
def home(): return render_template("home.html", site=public_site())

@app.get("/panel")
def panel(): return page()

@app.get("/login")
def login_page(): return redirect("/panel")

@app.post("/login")
def login():
    if site()["off"]: return redirect("/panel")
    u = request.form.get("user", "").strip().lower()
    pw = request.form.get("password", "")
    if not re.fullmatch(r"[a-z0-9_]{3,20}", u) or len(pw) < 6:
        return page("Username: 3-20 letters or numbers. Password: 6 or more characters."), 400
    with lock:
        n, t = fails.get(u, (0, 0))
        if n >= 5 and time.time() - t < 300: return page("Too many tries. Wait 5 minutes."), 429
        acc = load(u, "account.json")
        if not acc:
            os.makedirs(udir(u), exist_ok=True)
            save(u, "account.json", {"hash": generate_password_hash(pw, method="pbkdf2:sha256")})
        elif not check_password_hash(acc["hash"], pw):
            fails[u] = (n + 1, time.time())
            return page("Wrong password, or this username is taken."), 401
        fails.pop(u, None)
    session.clear(); session.update(user=u, ep=site()["epoch"], csrf=secrets.token_hex(16))
    return redirect("/panel")

@app.get("/api/status")
def status():
    u = current()
    if not u: return jsonify(msg="Please sign in"), 401
    bots = []
    for i in bot_ids(u):
        k = f"{u}/bots/{i}"; c = load(k)
        bots.append({"id": i, "admin": c.get("admin"), "guild": c.get("guild"),
                     "region": c.get("region"), "on": running(k)})
    sel = request.args.get("id", "")
    return jsonify(bots=bots, logs=list(logs.get(f"{u}/bots/{sel}", []))[-80:])

@app.post("/api/<action>")
def api(action):
    u = current()
    if not u or request.headers.get("X-CSRF") != session.get("csrf"):
        return jsonify(msg="Please sign in again"), 401
    f = request.form
    with lock:
        if site()["off"] or current() != u: return jsonify(msg="Website is offline"), 503
        if action == "logout": session.clear(); return jsonify(msg="")
        if action == "save":
            c = {k: f.get(k, "").strip() for k in ("uid", "password", "admin", "guild", "region")}
            if not all(c[k].isdigit() for k in ("uid", "admin", "guild")) or c["region"] not in REGIONS:
                return jsonify(msg="Fill every field. UIDs and Guild ID must be numbers."), 400
            bot_ids(u)
            key = f"{u}/bots/{c['uid']}"
            c["password"] = c["password"] or load(key).get("password", "")
            if not c["password"]: return jsonify(msg="Enter the bot password"), 400
            c["join"] = "join" in f
            os.makedirs(udir(key), exist_ok=True)
            save(key, "config.json", c)
            return jsonify(ok=True, id=c["uid"], msg=start(key))
        i = f.get("id", "")
        if i not in bot_ids(u): return jsonify(msg="Bot not found"), 404
        key = f"{u}/bots/{i}"
        if action == "start": return jsonify(msg=start(key))
        if action == "stop": stop(key); return jsonify(msg="Bot stopped")
        if action == "clear": logs.get(key, deque()).clear(); return jsonify(msg="Logs cleared")
        if action == "delete":
            stop(key); procs.pop(key, None); logs.pop(key, None)
            shutil.rmtree(udir(key))
            return jsonify(msg="Bot deleted")
    return jsonify(msg="Unknown action"), 404

@app.get("/api/site")
def site_api(): return jsonify(public_site())

@app.route("/admin-yasin", methods=["GET", "POST"])
def admin():
    error = ""
    if request.method == "POST":
        key = "admin:" + request.remote_addr
        n, t = fails.get(key, (0, 0))
        if n >= 5 and time.time() - t < 300: error = "Too many tries. Wait 5 minutes."
        elif hmac.compare_digest(request.form.get("password", "").encode(), ADMIN_PASSWORD.encode()):
            fails.pop(key, None); session.clear()
            session.update(admin=True, csrf=secrets.token_hex(16))
            return redirect("/admin-yasin")
        else:
            fails[key] = (n + 1, time.time()); error = "Wrong password"
    return render_template("admin.html", admin=session.get("admin"), csrf=session.get("csrf"), error=error)

def is_admin(): return session.get("admin")

@app.get("/admin-yasin/data")
def admin_data():
    if not is_admin(): return jsonify(msg="Sign in"), 401
    users = [{"name": n, "on": any(running(k) for k in list(procs) if k.startswith(n + "/"))} for n in sorted(os.listdir(DATA)) if os.path.isdir(udir(n))]
    return jsonify(site=public_site(), users=users)

@app.post("/admin-yasin/<action>")
def admin_action(action):
    if not is_admin() or request.headers.get("X-CSRF") != session.get("csrf"):
        return jsonify(msg="Sign in again"), 401
    f = request.form
    with lock:
        d = site()
        if action == "off":
            try: minutes = max(0, min(int(f.get("minutes") or 0), 10080))
            except ValueError: return jsonify(msg="Minutes must be a number"), 400
            d.update(off=True, message=f.get("message", "").strip()[:500],
                     until=time.time() + minutes * 60 if minutes else 0, epoch=d["epoch"] + 1)
            with open(SITE, "w") as out: json.dump(d, out)
            for name in list(procs): stop(name)
            return jsonify(msg="Website is off. All bots stopped.")
        if action == "on":
            d.update(off=False, until=0)
            with open(SITE, "w") as out: json.dump(d, out)
            return jsonify(msg="Website is on")
        if action == "stop":
            for k in list(procs):
                if k.startswith(f.get("user", "") + "/"): stop(k)
            return jsonify(msg="Bots stopped")
        if action == "logout": session.clear(); return jsonify(msg="")
    return jsonify(msg="Unknown action"), 404

if __name__ == "__main__":
    import logging; logging.getLogger("werkzeug").setLevel(logging.ERROR)
    print("Open: http://127.0.0.1:" + os.environ.get("PORT", "5000"))
    print("Admin page: /admin-yasin   Admin password:", ADMIN_PASSWORD)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), threaded=True)
