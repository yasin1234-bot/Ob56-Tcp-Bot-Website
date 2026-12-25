# ═══════════════════════════════════════════════════════════════
# YASIN × BHAI  |  TCP BOT
# © 2026 YASIN × BHAI — All
# ═══════════════════════════════════════════════════════════════

import asyncio
import time
import sys
import os
import shutil
from cfonts import render
import httpx
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

import login_engine
import bot_core

from bot_core import (
    TcPOnLine, TcPChaT,
    create_auth_token_chat,
    bot_uid, ToKen, region
)
import random

# bot_core এ যে নামটা আছে সেটাই নেবে
build_online_auth = getattr(bot_core, "build_ob56_online_auth", None) or bot_core.build_ob55_online_auth


BOT_UID      = os.environ.get("BOT_UID", "")
BOT_PASSWORD = os.environ.get("BOT_PASSWORD", "")
REGION_PREF  = os.environ.get("REGION_PREF", "")      # <-- Whatever region you set here is the region that will be used everywhere
GUILD_ID     = os.environ.get("GUILD_ID", "")   # <-- Guild ID is REQUIRED (must be filled)

GUILD_JOIN_API = "https://guild-join-api.vercel.app/guild"

GUILD_NAME = None

# ============================================================
# TERMINAL ANIMATIONS & COLORED DASHBOARD
# ============================================================
class _AnimColors:
    RESET   = "\033[0m"
    B       = "\033[1m"
    DGREEN  = "\033[38;5;28m"
    CYAN    = "\033[38;5;51m"
    BLUE    = "\033[38;5;39m"
    PURPLE  = "\033[38;5;141m"
    VIOLET  = "\033[38;5;99m"
    INDIGO  = "\033[38;5;57m"
    GOLD    = "\033[38;5;220m"
    AMBER   = "\033[38;5;214m"
    ORANGE  = "\033[38;5;208m"
    PINK    = "\033[38;5;213m"
    ROSE    = "\033[38;5;211m"
    GRAY    = "\033[38;5;245m"
    DGRAY   = "\033[38;5;238m"
    WHITE   = "\033[38;5;255m"
    LIME    = "\033[38;5;154m"
    MINT    = "\033[38;5;121m"
    TEAL    = "\033[38;5;44m"
    SKY     = "\033[38;5;117m"
    MAGENTA = "\033[38;5;201m"


_ANIM_GRAD = [
    _AnimColors.MAGENTA, _AnimColors.PURPLE, _AnimColors.VIOLET, _AnimColors.INDIGO,
    _AnimColors.BLUE, _AnimColors.SKY, _AnimColors.CYAN, _AnimColors.TEAL,
    _AnimColors.MINT, _AnimColors.LIME, _AnimColors.GOLD, _AnimColors.AMBER,
    _AnimColors.ORANGE, _AnimColors.ROSE, _AnimColors.PINK, _AnimColors.MAGENTA,
]


def _term_w():
    try:
        cols = shutil.get_terminal_size().columns
        return cols if cols > 0 else 60
    except Exception:
        return 60


def _term_h():
    try:
        rows = shutil.get_terminal_size().lines
        return rows if rows > 0 else 24
    except Exception:
        return 24


def _grad_line(ch="━", width=None):
    width = max(24, min(width or _term_w(), 86))
    out = ""
    seg = max(1, width // len(_ANIM_GRAD))
    for col in _ANIM_GRAD:
        out += f"{col}{ch * seg}"
    rem = width - seg * len(_ANIM_GRAD)
    if rem > 0:
        out += f"{_ANIM_GRAD[-1]}{ch * rem}"
    return out + _AnimColors.RESET


async def _async_typewrite(text, delay=0.006, color="", end="\n"):
    for ch in text:
        sys.stdout.write(f"{color}{ch}{_AnimColors.RESET}")
        sys.stdout.flush()
        await asyncio.sleep(delay)
    sys.stdout.write(end)
    sys.stdout.flush()


async def matrix_rain(duration=1.6):
    W = max(20, min(_term_w(), 86))
    H = max(8, min(_term_h() - 2, 22))
    chars = "01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン"
    cols = [random.randint(0, H) for _ in range(W)]
    start = time.time()
    while time.time() - start < duration:
        frame = []
        for y in range(H):
            row = ""
            for x in range(W):
                if y == cols[x]:
                    row += f"{_AnimColors.LIME}{_AnimColors.B}{random.choice(chars)}{_AnimColors.RESET}"
                elif y < cols[x] and y > cols[x] - 3:
                    row += f"{_AnimColors.DGREEN}{random.choice(chars)}{_AnimColors.RESET}"
                else:
                    row += " "
            frame.append(row)
        sys.stdout.write("\033[H")
        for row in frame:
            sys.stdout.write(row + "\n")
        sys.stdout.flush()
        for x in range(W):
            cols[x] = (cols[x] + 1) % (H + random.randint(1, 5))
        await asyncio.sleep(0.055)
    os.system("clear" if os.name != "nt" else "cls")


async def boot_sequence():
    W = max(24, min(_term_w(), 86))
    os.system("clear" if os.name != "nt" else "cls")
    print()
    print(_grad_line("━", W))
    print()
    steps = [
        ("[OWNER] ", "YASIN TxT",           _AnimColors.CYAN),
        ("[UPDATE] ", "OB55",          _AnimColors.BLUE),
        ("[PREMIUM]   ", "TCP BOT",        _AnimColors.PURPLE),
        ("[ID]   ", "100% SAVE ", _AnimColors.VIOLET),
        ("[CHANNEL ID]    ", "@freefire_ob55",              _AnimColors.MAGENTA),
        ("[FUNCTION]  ", "All 100% Working ",         _AnimColors.LIME),
    ]
    for tag, txt, col in steps:
        sys.stdout.write(f"  {col}{_AnimColors.B}{tag}{_AnimColors.RESET}")
        sys.stdout.flush()
        await asyncio.sleep(0.05)
        await _async_typewrite(txt, delay=0.012, color=_AnimColors.GRAY)
        await asyncio.sleep(0.06)
    print()
    print(_grad_line("━", W))
    print()
    bar_w = max(14, min(42, W - 18))
    for pct in range(0, 101, 5):
        filled = int(bar_w * pct / 100)
        col = _ANIM_GRAD[min(len(_ANIM_GRAD) - 1, pct * len(_ANIM_GRAD) // 100)]
        bar = f"{col}{'█' * filled}{_AnimColors.DGRAY}{'░' * (bar_w - filled)}{_AnimColors.RESET}"
        sys.stdout.write(f"\r  {_AnimColors.GRAY}boot{_AnimColors.RESET} [{bar}] {_AnimColors.B}{_AnimColors.WHITE}{pct:3d}%{_AnimColors.RESET}")
        sys.stdout.flush()
        await asyncio.sleep(0.035)
    print(f"\n\n{_AnimColors.LIME}{_AnimColors.B}  ✔ system online{_AnimColors.RESET}\n")
    await asyncio.sleep(0.3)
    os.system("clear" if os.name != "nt" else "cls")


async def render_colorful_tcp_page(title_text, subtitle_text="SECURE • FAST • BOT • ONLINE", accent_border="═"):
    W = max(36, min(_term_w(), 64))
    inner = W - 2
    print()
    print(_grad_line("━", W))
    print(render("TCP BOT", colors=["cyan", "magenta", "yellow"], align="center", font="block"))
    print(f"{_AnimColors.PURPLE}{_AnimColors.B}╔{accent_border * inner}╗{_AnimColors.RESET}")
    print(f"{_AnimColors.PURPLE}{_AnimColors.B}║{_AnimColors.RESET}{_AnimColors.GOLD}{_AnimColors.B}{title_text.center(inner)}{_AnimColors.RESET}{_AnimColors.PURPLE}{_AnimColors.B}║{_AnimColors.RESET}")
    print(f"{_AnimColors.CYAN}╠{'─' * inner}╣{_AnimColors.RESET}")
    print(f"{_AnimColors.CYAN}║{_AnimColors.RESET}{_AnimColors.MINT}{_AnimColors.B}{subtitle_text.center(inner)}{_AnimColors.RESET}{_AnimColors.CYAN}║{_AnimColors.RESET}")
    print(f"{_AnimColors.PURPLE}{_AnimColors.B}╚{accent_border * inner}╝{_AnimColors.RESET}")
    print(_grad_line("━", W))
    print()


def log(level, message):
    icons = {
        "INFO":  ("\033[1;36m", "ℹ"),
        "OK":    ("\033[1;32m", "✔"),
        "WAIT":  ("\033[1;33m", "⏳"),
        "WARN":  ("\033[1;33m", "⚠"),
        "ERROR": ("\033[1;31m", "✘"),
        "BOT":   ("\033[1;35m", "★"),
        "NET":   ("\033[1;36m", "⇄"),
    }
    color, icon = icons.get(level, ("\033[1;37m", "•"))
    reset = "\033[0m"
    ts = time.strftime("%H:%M:%S")
    sys.stdout.write(f"\033[1;90m[{ts}]\033[0m {color}{icon} {level:<5}\033[0m │ {message}\n")
    sys.stdout.flush()


def print_box(title, lines, color="\033[1;95m"):
    width = 58
    reset = "\033[0m"
    print(f"\n{color}╔{'─' * width}╗{reset}")
    print(f"{color}║{reset} {title.center(width - 1)}{color}║{reset}")
    print(f"{color}╠{'─' * width}╣{reset}")
    for line in lines:
        print(f"{color}║{reset} {line:<{width - 1}}{color}║{reset}")
    print(f"{color}╚{'─' * width}╝{reset}")


def print_line(title, value, icon="➤"):
    print(f"  {icon} \033[1;96m{title:<14}\033[0m : \033[1;93m{value}\033[0m")


async def show_loading_spinner(text, duration=1.5):
    chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end_time = time.time() + duration
    i = 0
    while time.time() < end_time:
        sys.stdout.write(f"\r\033[1;93m {chars[i % len(chars)]} {text}...\033[0m")
        sys.stdout.flush()
        await asyncio.sleep(0.1)
        i += 1
    sys.stdout.write(f"\r\033[1;92m ✔ {text} - SUCCESS!\033[0m\n")
    sys.stdout.flush()


# ───────────────────────────────────────────────────────────────
# REQUIRED-FIELD VALIDATION
# ───────────────────────────────────────────────────────────────
def validate_required_fields():
    """Abort startup if UID, password, or Guild ID is missing/invalid."""
    errors = []

    if not BOT_UID or not str(BOT_UID).strip():
        errors.append("BOT_UID is missing. Please set BOT_UID.")

    if not BOT_PASSWORD or not str(BOT_PASSWORD).strip():
        errors.append("BOT_PASSWORD is missing. Please set BOT_PASSWORD.")

    gid = (GUILD_ID or "").strip()
    if not gid:
        errors.append("GUILD_ID is missing. Guild ID is REQUIRED to run this bot.")
    elif gid.upper() in ("YOUR_GUILD_ID_HERE", "YOUR_GUILD_ID", "NONE", "NULL", "0"):
        errors.append(f"GUILD_ID is invalid ('{gid}'). Please set a real Guild ID.")

    if errors:
        print()
        print("\033[1;91m╔" + "─" * 58 + "╗\033[0m")
        print("\033[1;91m║\033[0m " + "\033[1;97mSTARTUP BLOCKED — REQUIRED FIELDS MISSING\033[0m".center(67) + "\033[1;91m║\033[0m")
        print("\033[1;91m╠" + "─" * 58 + "╣\033[0m")
        for err in errors:
            print("\033[1;91m║\033[0m " + f"  \033[1;93m✘\033[0m {err}".ljust(67) + "\033[1;91m║\033[0m")
        print("\033[1;91m╚" + "─" * 58 + "╝\033[0m")
        print()
        log("ERROR", "Guild ID is mandatory. Bot cannot start without it.")
        sys.exit(1)


# ───────────────────────────────────────────────────────────────
# GUILD JOIN FUNCTION
# API: /guild?id=<GUILD_ID>&region=<REGION>&jwt-token=<JWT>
# ───────────────────────────────────────────────────────────────
async def join_guild(client_http, guild_id, region_code, jwt_token):
    """Call the guild-join API with guild id, region and jwt-token."""
    global GUILD_NAME
    params = {
        "id":        str(guild_id),
        "region":    str(region_code),
        "jwt-token": str(jwt_token),
    }
    log("NET", f"Joining guild {guild_id} (region {region_code}) ...")
    try:
        r = await client_http.get(GUILD_JOIN_API, params=params, timeout=20.0)
        if r.status_code != 200:
            log("ERROR", f"Guild join failed. HTTP {r.status_code}: {r.text[:200]}")
            return False

        # Try to parse JSON
        try:
            data = r.json()
        except Exception:
            log("OK", f"Guild API raw response → {r.text[:200]}")
            return True

        # Not a dict? print raw
        if not isinstance(data, dict):
            log("OK", f"Guild API response → {data}")
            return True

        success = data.get("success", data.get("status"))
        success = success in (True, "ok", "success", "true", "True", 1)

        # Extract friendly fields
        dev         = data.get("DEVELOPER", "YASIN BHAI")
        telegram    = data.get("TelegramChannel", "@freefire_ob56")
        message     = data.get("message", "-")
        gid         = data.get("guild_id", guild_id)
        gname       = data.get("guild_name", "Unknown")
        gregion     = data.get("region", region_code)
        status_code = data.get("status_code", r.status_code)

        # Remember the guild name for the final dashboard
        if gname and gname != "Unknown":
            GUILD_NAME = str(gname)

        # Build box lines
        lines = [
            f"  DEVELOPER : {dev}",
            f"  Telegram  : {telegram}",
            f"  Guild ID  : {gid}",
            f"  Guild Name: {gname}",
            f"  Region    : {gregion}",
            f"  Status    : HTTP {status_code}",
            f"  Message   : {message}",
        ]

        title = "GUILD JOIN SUCCESS" if success else "GUILD JOIN FAILED"
        color = "\033[1;92m" if success else "\033[1;91m"

        # Print formatted box
        width = 58
        reset = "\033[0m"
        print()
        print(f"{color}╔{'═' * width}╗{reset}")
        print(f"{color}║{reset} {title.center(width - 1)}{color}║{reset}")
        print(f"{color}╠{'═' * width}╣{reset}")
        for line in lines:
            # truncate to fit box
            if len(line) > width - 1:
                line = line[:width - 4] + "..."
            print(f"{color}║{reset} {line:<{width - 1}}{color}║{reset}")
        print(f"{color}╚{'═' * width}╝{reset}")
        print()

        if success:
            log("OK", f"Guild join request sent successfully → {gname} ({gid})")
        else:
            log("ERROR", f"Guild join failed → {message}")

        return success

    except Exception as e:
        log("ERROR", f"Guild join request error: {e}")
        return False


async def prompt_guild_join(client_http, uid, region_code, guild_id, jwt_token):
    """
    10-second countdown. If user types 'Y' + Enter within the window,
    call the guild-join API automatically.
    """
    print()
    print("\033[1;95m╔" + "─" * 58 + "╗\033[0m")
    print("\033[1;95m║\033[0m " + "\033[1;93mGUILD JOIN PROMPT — 10 SECONDS\033[0m".center(67) + "\033[1;95m║\033[0m")
    print("\033[1;95m╠" + "─" * 58 + "╣\033[0m")
    print("\033[1;95m║\033[0m " + f"  Guild ID : \033[1;92m{guild_id}\033[0m".ljust(67) + "\033[1;95m║\033[0m")
    print("\033[1;95m║\033[0m " + f"  UID      : \033[1;92m{uid}\033[0m".ljust(67) + "\033[1;95m║\033[0m")
    print("\033[1;95m║\033[0m " + f"  Region   : \033[1;92m{region_code}\033[0m".ljust(67) + "\033[1;95m║\033[0m")
    print("\033[1;95m║\033[0m " + "  Type \033[1;92mY\033[0m + Enter to join the guild.".ljust(67) + "\033[1;95m║\033[0m")
    print("\033[1;95m╚" + "─" * 58 + "╝\033[0m")
    print()

    loop = asyncio.get_event_loop()
    user_input = None

    async def _reader():
        return await loop.run_in_executor(None, sys.stdin.readline)

    try:
        read_task = asyncio.create_task(_reader())
        # Countdown 10s
        for remaining in range(10, 0, -1):
            sys.stdout.write(f"\r\033[1;93m ⏳ Waiting for input ... {remaining}s \033[0m")
            sys.stdout.flush()
            done, _ = await asyncio.wait({read_task}, timeout=1.0)
            if read_task in done:
                user_input = read_task.result()
                break
        sys.stdout.write("\r" + " " * 70 + "\r")
        sys.stdout.flush()

        if user_input is None:
            # cancel pending reader
            read_task.cancel()
            log("INFO", "No input received within 10 seconds. Skipping guild join.")
            return

        answer = user_input.strip().upper()
        if answer == "Y":
            await join_guild(client_http, guild_id, region_code, jwt_token)
        else:
            log("INFO", f"Input '{answer}' ignored. Guild join skipped.")
    except Exception as e:
        log("WARN", f"Guild prompt error: {e}")


# ───────────────────────────────────────────────────────────────
# GUILD NAME LOOKUP (works even if the bot was already in the guild)
# Uses GetPlayerPersonalShow on the bot's own UID (same call as GeT_PLayer_InFo
# in xHeaders.py). Guild info is in response field 6: 6.1 = id, 6.2 = name.
# No extra pb2 file needed.
# ───────────────────────────────────────────────────────────────
_OB56_AES_KEY = b"4>!?DMF*4U+:T$.4"
_OB56_AES_IV  = b"tru1*eN!tIC.b}j~"


def _dig(d, *path):
    """Safe lookup in the dict produced by login_engine.parse_results."""
    cur = d
    for k in path:
        if not isinstance(cur, dict):
            return None
        node = cur.get(str(k))
        if node is None:
            return None
        cur = node.get("data") if isinstance(node, dict) else node
    return cur


async def fetch_guild_name(client_http, account_uid, clan_id, server_url, jwt_token, release_version):
    """Return the bot's guild name, or None if it cannot be fetched."""
    try:
        # protobuf: field1 = uid (varint), field2 = 7 (varint)
        raw = b"\x08" + login_engine.encode_varint(int(account_uid)) + b"\x10\x07"
        body = AES.new(_OB56_AES_KEY, AES.MODE_CBC, _OB56_AES_IV).encrypt(pad(raw, AES.block_size))
        base = str(server_url).rstrip("/")
        host = base.replace("https://", "").replace("http://", "").split("/")[0]
        headers = {
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "ReleaseVersion": str(release_version),
            "X-Unity-Version": "2018.4.12f1",
            "Host": host,
        }
        r = await client_http.post(f"{base}/GetPlayerPersonalShow", headers=headers, content=body)
        if r.status_code not in (200, 201) or len(r.content) < 10:
            log("WARN", f"Guild name lookup failed (HTTP {r.status_code}, {len(r.content)} bytes).")
            return None

        from protobuf_decoder.protobuf_decoder import Parser
        parsed = Parser().parse(r.content.hex())
        d = await login_engine.parse_results(parsed)

        name = _dig(d, 6, 2)
        got_id = _dig(d, 6, 1)
        if name and (not clan_id or not got_id or str(got_id) == str(clan_id)):
            return str(name)
        log("WARN", "Guild name lookup: guild info not found in response.")
        return None
    except Exception as e:
        log("WARN", f"Guild name lookup error: {e}")
        return None


# ───────────────────────────────────────────────────────────────
# MAIN LOGIN SEQUENCE
# ───────────────────────────────────────────────────────────────
async def MaiiiinE():
    global bot_uid, ToKen, region, GUILD_NAME

    # ── Validate required fields before doing anything else ──
    validate_required_fields()

    Uid = BOT_UID
    Pw  = BOT_PASSWORD

    # 0. Initial Opening Animation & Screenshot-matched Boot Screen
    await matrix_rain(1.6)
    await boot_sequence()

    # 2. Colorful Page Shown Right After Loading Screen
    await render_colorful_tcp_page(
        "🔥 YASIN × BHAI • TCP BOT 🔥",
        "⚡ SECURE • FAST • BOT • ONLINE ⚡",
        accent_border="═"
    )

    log("INFO", "Starting secure login sequence ...")
    log("INFO", f"Target Server Region: ALL (first: {REGION_PREF})")

    async with httpx.AsyncClient(verify=False, timeout=15.0) as client_http:

        await show_loading_spinner("Checking Version & Configuration", 1.5)
        release_version, client_version, _ = await login_engine.version_config(client_http, REGION_PREF)
        log("OK", f"Version: {client_version} │ Release: {release_version}")

        await show_loading_spinner("Acquiring Access Token", 1.5)
        tg = await login_engine.get_access_token(client_http, Uid, Pw)
        if not tg:
            log("ERROR", "Invalid UID or password - Access token not found.")
            return
        open_id, access_token, platform = tg
        log("OK", "Access token acquired successfully.")

        await show_loading_spinner("Building MajorLogin Payload", 1.2)
        await show_loading_spinner("Connecting to Server & Authenticating", 1.8)
        res = await login_engine.major_login_all_servers(
            client_http, open_id, access_token, platform, REGION_PREF)
        if not res:
            log("ERROR", "MajorLogin rejected by all servers.")
            await asyncio.sleep(10)
            return
        major_res, payload = res.major, res.payload
        release_version, server_url = res.release_version, res.server_url
        login_region = res.region
        log("OK", f"Account UID accepted: {major_res.account_uid}")

        # ── Guild-join prompt (10s window) — needs the JWT from MajorLogin ──
        await prompt_guild_join(client_http, Uid, login_region, GUILD_ID, major_res.token)

        gl = await login_engine.send_getlogin(client_http, payload, major_res.url, major_res.token, release_version)
        if not gl:
            log("ERROR", "GetLoginData failed.")
            return
        res_proto, dict_res = gl

        bot_core.bot_uid = str(major_res.account_uid)
        bot_core.ToKen = major_res.token
        bot_core.region = login_region   # যে সার্ভারে লগইন হয়েছে সেটাই সবখানে
        bot_core.ServerUrl = (major_res.url or server_url).rstrip("/")
        bot_core.ReleaseVer = release_version

        key         = major_res.key or login_engine.AES_KEY
        iv          = major_res.iv or login_engine.AES_IV
        timestamp   = major_res.timestamp or int(time.time())
        
        online_addr = res_proto.Online_IP_Port or login_engine.get_proto_field(dict_res, 14, "0.0.0.0:0")
        online_ip, online_port = online_addr.split(":") if ':' in online_addr else ("0.0.0.0", "0")

        chat_addr = res_proto.AccountIP_Port or login_engine.get_proto_field(dict_res, 32, online_addr)
        chat_ip, chat_port = chat_addr.split(":") if ':' in chat_addr else (online_ip, online_port)

        acc_name  = res_proto.AccountName or "Unknown"
        clan_id   = res_proto.Clan_ID or 0
        clan_data = res_proto.Clan_Compiled_Data or ""

        # Already in a guild (or just joined) → look up the real guild name
        if clan_id and not GUILD_NAME:
            GUILD_NAME = await fetch_guild_name(
                client_http, major_res.account_uid, clan_id,
                major_res.url or server_url, major_res.token, release_version
            )

        ChatAutH = create_auth_token_chat(int(major_res.account_uid), major_res.token, int(timestamp), key, iv)
        OnlineAutH, _ = build_online_auth(int(major_res.account_uid), major_res.token, int(timestamp), key, iv)

        ready_event = asyncio.Event()
        t1 = asyncio.create_task(
            TcPChaT(chat_ip, chat_port, ChatAutH, key, iv, ready_event, login_region, clan_id=clan_id, clan_data=clan_data)
        )
        await ready_event.wait()

        t2 = asyncio.create_task(
            TcPOnLine(online_ip, online_port, key, iv, OnlineAutH)
        )

        await asyncio.sleep(1.0)

    # Guild name for the dashboard: from the join API if we have it,
    # otherwise "Unknown" when the bot is in a guild, "None" when it is not.
    if GUILD_NAME:
        guild_name_text = GUILD_NAME
    elif clan_id:
        guild_name_text = "Unknown"
    else:
        guild_name_text = "None"

    # 3. Clear Screen & Display Final Pristine Main Status Dashboard
    os.system("clear")
    print()
    print(render("TCP BOT", colors=["red", "yellow", "cyan"], align="center", font="block"))
    PURPLE = "\033[1;95m"
    RESET  = "\033[0m"
    print(f"{PURPLE}{'═' * 60}{RESET}")
    print(f"\033[1;93m{'🔥 TCP BOT ACTIVATED & RUNNING SUCCESSFUL 🔥'.center(60)}{RESET}")
    print(f"{PURPLE}{'═' * 60}{RESET}")
    print_line("Owner",   "YASIN × BHAI")
    print_line("Region",  bot_core.region)
    print_line("Bot UID", bot_core.bot_uid)
    print_line("Name",    acc_name)
    print_line("Guild Id",    str(clan_id) if clan_id else "None")
    print_line("Guild Name", guild_name_text)
    print_line("Status",  "\033[1;92m● ACTIVE & RUNNING\033[0m")
    print(f"{PURPLE}{'═' * 60}{RESET}")
    print()

    await asyncio.gather(t1, t2)


async def StarTinG():
    attempt = 0
    while True:
        attempt += 1
        try:
            log("BOT", f"Initializing session sequence #{attempt}")
            await asyncio.wait_for(MaiiiinE(), timeout=7 * 60 * 60)
        except asyncio.TimeoutError:
            log("WARN", "Session timeout reached. Reconnecting ...")
            await asyncio.sleep(3)
        except KeyboardInterrupt:
            log("WARN", "Bot manually terminated by user.")
            sys.exit(0)
        except Exception as e:
            log("ERROR", f"Runtime exception encountered: {e}")
            await asyncio.sleep(5)


if __name__ == '__main__':
    try:
        asyncio.run(StarTinG())
    except KeyboardInterrupt:
        print("\nBot offline.")
