# ═══════════════════════════════════════════════════════════════
#  MUSIC SYSTEM (Music TCP Bot থেকে নেওয়া) - OB56 TCP Bot এর জন্য
#  লাগবে: ffmpeg, yt-dlp, এবং একই ফোল্ডারে s1.mp3
# ═══════════════════════════════════════════════════════════════
import asyncio, json, os, random, re, shutil, socket, struct, tempfile, time
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TRACK = os.path.join(BASE_DIR, "s1.mp3")
INVITE_TRACK = os.path.join(BASE_DIR, "invite.mp3")   # ইনভাইট ভয়েস
STICKER_TRACK = os.path.join(BASE_DIR, "gorib.mp3")   # স্টিকার ভয়েস
EMOTE_TRACK = os.path.join(BASE_DIR, "fa.mp3")        # ইমোট ভয়েস
TITLE_TRACK = os.path.join(BASE_DIR, "title.mp3")     # টাইটেল ভয়েস
NOOB_TRACK = os.path.join(BASE_DIR, "noob.mp3")       # noob ভয়েস
HELP_TRACK = os.path.join(BASE_DIR, "help.mp3")       # help ভয়েস
MAX_SECONDS = 900      # ১৫ মিনিটের বড় গান ডাউনলোড হবে না (RAM বাঁচাতে)
MAX_PLAYLIST = 30

# ── Cache ও playlist সেভ ─────────────────────────────────────
PLAYLIST_FILE = os.path.join(BASE_DIR, "music_playlist.json")
CACHE_DIR = os.path.join(BASE_DIR, "music_cache")
MAX_CACHE_FILES = 60
YTDLP_COOKIES = os.environ.get("YTDLP_COOKIES", "")   # YouTube bot-check এ cookies.txt এর path

# সার্চের ফলাফল সিলেক্ট করার কমান্ড: /a = ১ নম্বর, /b = ২ নম্বর ... /e = ৫ নম্বর
SEARCH_LABELS = ["a", "b", "c", "d", "e"]
PICK_CMDS = {f"/{l}": i for i, l in enumerate(SEARCH_LABELS)}

APP_ID = "FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97"
VOICE_DISPATCHERS = [("148.222.67.12", 6674), ("148.222.82.60", 6674)]
VOICE_UUID = "549d9699-0c7f-4b19-89c5-4f5b56ea9708"
UDP_TOKEN = 0x6050BE7E
UDP_HELLO_K = bytes.fromhex("e4060000")
UDP_SILENCE = b"\xf8\xff\xfe"   # আসল নীরব Opus frame (ঝিরঝির বন্ধ)


def _voice_device_id(region: str = "BD") -> str:
    reg = str(region or "BD").upper()
    return f"{APP_ID}{reg}"


def _vi(n: int) -> bytes:
    o = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        o.append(b | (0x80 if n else 0))
        if not n:
            return bytes(o)


def _vs(f: int, v) -> bytes:
    b = v.encode() if isinstance(v, str) else v
    return _vi((f << 3) | 2) + _vi(len(b)) + b


def _vn(f: int, v: int) -> bytes:
    return _vi(f << 3) + _vi(int(v))


def _voice_inner(cmd_type: int, device_id: str) -> bytes:
    return (
        _vn(1, cmd_type) + _vn(2, 11) + _vn(3, 1) + _vs(4, "samsung") + _vs(5, "14")
        + _vn(6, 562135118) + _vs(7, "armeabi-v7a") + _vs(8, "") + _vs(9, VOICE_UUID)
        + _vs(10, device_id[:42]) + _vs(11, "voice") + _vs(12, "SM-E135F")
        + _vn(13, 1) + _vs(14, "exynos850")
    )


def built_voice_server_packet(chat_id: str, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(17, device_id)
    body = _vs(1, f"{device_id}_{chat_id}") + _vs(2, inner) + _vn(3, 2) + _vs(4, "ie")
    return struct.pack(">I", len(body)) + body


def built_voice_auth_packet(chat_id: str, uid: int, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(7, device_id)
    body = (
        _vs(1, inner) + _vs(2, f"{device_id}_{chat_id}") + _vn(4, 5) + _vn(5, 1) + _vn(6, 1104)
        + _vn(7, 0) + _vn(8, 0) + _vn(10, 1) + _vs(11, str(uid)) + _vn(12, 0) + _vn(14, 0) + _vn(16, 1)
    )
    return struct.pack(">I", len(body)) + body


def built_voice_ping_packet(session: int, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(9, device_id)
    body = _vs(1, inner) + _vn(2, int(session))
    return struct.pack(">I", len(body)) + body


def built_voice_bin_packet(session: int, uid: int, chat_id: str, server_ip: str, port: int, stamp: int, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    s16 = lambda x: (lambda b: struct.pack(">H", len(b)) + b)(x.encode() if isinstance(x, str) else x)
    body = (
        bytes.fromhex("feffff7f04b50001")
        + s16(VOICE_UUID)
        + s16(device_id[:42])
        + s16(device_id[42:] + "_" + str(chat_id))
        + s16(str(uid))
        + b"\x00\x00\x00\x00"
        + struct.pack(">H", int(session))
        + s16("0.0.0.0")
        + s16(server_ip)
        + b"\x00\x00"
        + struct.pack(">H", int(port))
        + struct.pack(">I", stamp & 0xFFFFFFFF)
        + b"\x00\x00\x00\x00"
    )
    return struct.pack(">I", len(body)) + body


def built_voice_type30_packet(session: int, chat_id: str, value: int = 1073121296, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    inner = _voice_inner(0x1E, device_id)
    body = _vs(1, inner) + _vn(2, int(session)) + _vs(3, f"{device_id}_{chat_id}") + _vn(4, int(value))
    return struct.pack(">I", len(body)) + body


def built_voice_join_batch(session: int, uid: int, chat_id: str, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    frame = lambda b: struct.pack(">I", len(b)) + b
    session = int(session)
    pkt_a = frame(_vs(1, _voice_inner(0x18, device_id)) + _vn(2, session) + _vs(3, str(uid)) + _vn(4, 0) + _vn(5, 0))
    pkt_b = frame(_vs(1, _voice_inner(0x18, device_id)) + _vn(2, session) + _vs(3, str(uid)) + _vn(4, 1) + _vn(5, 0))
    pkt_c = frame(
        _vs(1, _voice_inner(0x23, device_id)) + _vn(2, session) + _vs(3, f"{device_id}_{chat_id}")
        + _vn(4, 0) + _vn(5, 2**64 - 1) + _vn(6, 1)
    )
    return pkt_a + pkt_b + pkt_c


def built_voice_all_packet(session: int, chat_id: str, region: str = "BD") -> bytes:
    device_id = _voice_device_id(region)
    body = _vs(1, _voice_inner(0x37, device_id)) + _vn(2, int(session)) + _vs(3, f"{device_id}_{chat_id}") + _vs(4, "all")
    return struct.pack(">I", len(body)) + body


def built_udp_hello(session: int, token: int = UDP_TOKEN) -> bytes:
    return bytes([0x71, 0, 0, 0]) + UDP_HELLO_K + struct.pack(">II", token, int(session))


def built_udp_audio(seq: int, ts: int, session: int, opus_frame: bytes, ssrc: int) -> bytes:
    return b"\x41\x6f" + struct.pack(">HIII", seq & 0xFFFF, ts & 0xFFFFFFFF, ssrc & 0xFFFFFFFF, int(session)) + opus_frame


async def opus_frames_from_file(path: str, bitrate: str = "24k") -> List[bytes]:
    if not os.path.exists(path):
        print(f"[AUDIO] File not found: {path}")
        return []
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-loglevel", "error", "-i", path, "-vn", "-ac", "1", "-ar", "48000",
        "-c:a", "libopus", "-application", "voip", "-frame_duration", "20",
        "-b:a", bitrate, "-cutoff", "8000", "-f", "ogg", "pipe:1",
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    data, err = await proc.communicate()
    if proc.returncode != 0 or not data:
        print(f"[AUDIO] ffmpeg failed: {err.decode(errors='ignore')[:200]}")
        return []
    pk, cur, p = [], b"", 0
    while p + 27 <= len(data) and data[p:p + 4] == b"OggS":
        n = data[p + 26]
        seg = data[p + 27:p + 27 + n]
        q = p + 27 + n
        for l in seg:
            cur += data[q:q + l]
            q += l
            if l < 255:
                pk.append(cur)
                cur = b""
        p = q
    return pk[2:]


def _clean_track_title(raw: str, max_len: int = 26) -> str:
    """Shorten YouTube titles cleanly for Free Fire's narrow in-game chat box."""
    s = str(raw or "Unknown").strip()
    s = re.sub(r'["\'`]+', "", s)
    s = re.sub(r'\([^)]*(?:official|lyric|audio|video|hd|4k|8k|full\s*song|slowed|reverb|status)[^)]*\)', '', s, flags=re.I)
    s = re.sub(r'\[[^\]]*(?:official|lyric|audio|video|hd|4k|8k|full\s*song)[^\]]*\]', '', s, flags=re.I)
    if "|" in s:
        parts = [p.strip() for p in s.split("|") if p.strip()]
        ascii_parts = [p for p in parts if any("a" <= c.lower() <= "z" for c in p)]
        s = ascii_parts[0] if ascii_parts else parts[0]
    s = re.sub(r'\s+', ' ', s).strip(" -|/,.")
    if len(s) > max_len:
        cut = s[:max_len].rstrip(" -|/,(")
        if " " in cut and len(cut) > 12:
            cut = cut.rsplit(" ", 1)[0]
        s = cut.rstrip(" -|/,(")
    return s or "Track"


def _video_id(url: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/)([\w-]{6,})", url or "")
    return m.group(1) if m else re.sub(r"\W", "_", url or "x")[-40:]


def _file_ok(path: str) -> bool:
    return os.path.exists(path) and os.path.getsize(path) > 1024


def _ytdlp_args(outtmpl: str, url: str, attempt: int = 0) -> List[str]:
    args = ["-f", "bestaudio/best", "-x", "--audio-format", "mp3",
            "--no-playlist", "--no-warnings", "-o", outtmpl]
    if attempt == 1:   # ২য় চেষ্টায় অন্য client দিয়ে আবার চেষ্টা
        args += ["--extractor-args", "youtube:player_client=web"]
    if YTDLP_COOKIES and os.path.exists(YTDLP_COOKIES):
        args += ["--cookies", YTDLP_COOKIES]
    return args + [url]


def _load_playlist():
    try:
        with open(PLAYLIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = [s for s in data.get("playlist", []) if isinstance(s, dict) and s.get("url")]
        items = items[:MAX_PLAYLIST]
        idx = int(data.get("index", -1))
        if idx >= len(items):
            idx = len(items) - 1
        return items, idx
    except Exception:
        return [], -1


class VoiceUDP:
    def __init__(self, ip: str, port: int, session: int, idle_silence: bool = True):
        self.ip, self.port, self.session = ip, int(port), int(session)
        self.idle_silence = idle_silence
        self.ssrc = random.getrandbits(32)
        self.start_ts = random.randint(0x10000000, 0x3FFFFFFF)
        self.ts = self.start_ts
        self.seq = random.getrandbits(16)
        self.transport = None
        self.task = None
        self.hello_ev = asyncio.Event()
        self.rx_count = 0
        self.queue: List[bytes] = []
        self.stats = {}
        self.is_running = False

    def _rx(self, data: bytes):
        self.rx_count += 1
        if data[:1] == b"\x71":
            self.hello_ev.set()
            print(f"[UDP] RX hello echo OK ({len(data)}B)")
            return
        if len(data) >= 16 and data[0] == 0x41:
            ssrc, sess = struct.unpack(">II", data[8:16])
            if ssrc == self.ssrc or sess == self.session:
                return
            payload = data[16:]
            st = self.stats.setdefault(sess, [0, 0])
            st[0] += 1
            if len(payload) > 1:
                st[1] += 1
                if st[1] == 1:
                    print(f"[UDP] First SPEECH frame from session={sess} ssrc={ssrc:08x} ({len(payload)}B)")

    async def hello(self, tries: int = 3, wait: float = 1.0) -> bool:
        outer = self
        class _Proto(asyncio.DatagramProtocol):
            def datagram_received(self, data, addr):
                outer._rx(data)
        loop = asyncio.get_running_loop()
        self.transport, _ = await loop.create_datagram_endpoint(_Proto, remote_addr=(self.ip, self.port))
        for _ in range(tries):
            pkt = built_udp_hello(self.session)
            self.transport.sendto(pkt)
            print(f"[UDP] TX hello -> {self.ip}:{self.port}")
            try:
                await asyncio.wait_for(self.hello_ev.wait(), wait)
                return True
            except asyncio.TimeoutError:
                pass
        print("[UDP] Warning: hello echo timeout (UDP may still work)")
        return False

    def start_stream(self):
        if self.task is None:
            self.is_running = True
            self.task = asyncio.create_task(self._run())

    async def _run(self):
        nxt = time.monotonic()
        speech_tx = 0
        tail = idle = 0
        try:
            while self.is_running:
                if self.queue:
                    frame = self.queue.pop(0)
                    speech_tx += 1
                    if speech_tx % 250 == 1:
                        print(f"[UDP] TX speech frame #{speech_tx} ({len(frame)}B, q={len(self.queue)})")
                    tail, idle = 25, 0
                else:
                    # ভয়েস শেষে আধা সেকেন্ড নীরবতা, তারপর শুধু ৫ সেকেন্ডে ১টা (connection ধরে রাখতে)
                    idle += 1
                    send = self.idle_silence and (tail > 0 or idle % 250 == 0)
                    tail = max(tail - 1, 0)
                    frame = UDP_SILENCE if send else None
                if frame is not None and self.transport is not None:
                    self.transport.sendto(built_udp_audio(self.seq, self.ts, self.session, frame, self.ssrc))
                    self.seq = (self.seq + 1) & 0xFFFF
                self.ts = (self.ts + 960) & 0xFFFFFFFF
                nxt += 0.02
                d = nxt - time.monotonic()
                if d > 0:
                    await asyncio.sleep(d)
                else:
                    nxt = time.monotonic()
        except asyncio.CancelledError:
            pass
        finally:
            self.is_running = False

    def stop_audio(self):
        self.queue.clear()

    async def stop(self):
        self.is_running = False
        self.queue.clear()
        if self.task:
            self.task.cancel()
            try: await self.task
            except Exception: pass
            self.task = None
        if self.transport:
            self.transport.close()
            self.transport = None


async def send_voice_server(chat_id: str, region: str = "BD", timeout: float = 8.0) -> Optional[Dict]:
    def _decode(body: bytes):
        def _rv(d, p):
            r = s = 0
            while p < len(d):
                b = d[p]; p += 1
                r |= (b & 0x7F) << s
                if not (b & 0x80): return r, p
                s += 7
            raise ValueError("truncated varint")
        out, p = {}, 0
        while p < len(body):
            t, p = _rv(body, p)
            fn, wt = t >> 3, t & 7
            if wt == 0:
                v, p = _rv(body, p)
            elif wt == 2:
                l, p = _rv(body, p)
                v = body[p:p + l]; p += l
                try:
                    x = v.decode()
                    v = x if x.isprintable() else v
                except Exception:
                    pass
            else:
                raise ValueError(f"unsupported wire type {wt}")
            out[fn] = v
        return out

    pkt = built_voice_server_packet(chat_id, region)
    for host, port in VOICE_DISPATCHERS:
        writer = None
        try:
            print(f"[VOICE] Connecting dispatcher {host}:{port} | room={region}_{chat_id}")
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, int(port)), timeout)
            writer.write(pkt[:4]); await writer.drain()
            writer.write(pkt[4:]); await writer.drain()
            hdr = await asyncio.wait_for(reader.readexactly(4), timeout)
            n = struct.unpack(">I", hdr)[0]
            if n == 0 or n > 65535:
                continue
            body = await asyncio.wait_for(reader.readexactly(n), timeout)
            res = _decode(body)
            ip, prt = res.get(1), res.get(2)
            if isinstance(ip, str) and isinstance(prt, int):
                print(f"[VOICE] Redirect -> {ip}:{prt}")
                return res
        except Exception as e:
            print(f"[VOICE] Dispatcher {host}:{port} error: {e}")
        finally:
            if writer:
                writer.close()
                try: await writer.wait_closed()
                except Exception: pass
    return None


async def run_voice_session(bot, ip: str, port: int, chat_id: str, uid: int, audio_file: str = "s1.mp3", cleanup: bool = False, timeout: float = 8.0):
    region = str(getattr(bot, "region", "BD") or "BD").upper()

    def _rv(d, p):
        r = s = 0
        while p < len(d):
            b = d[p]; p += 1
            r |= (b & 0x7F) << s
            if not (b & 0x80): return r, p
            s += 7
        raise ValueError("truncated varint")

    def _decode(body):
        out, p = {}, 0
        while p < len(body):
            t, p = _rv(body, p)
            fn, wt = t >> 3, t & 7
            if wt == 0:
                v, p = _rv(body, p)
            elif wt == 2:
                l, p = _rv(body, p)
                raw = body[p:p + l]; p += l
                if not raw:
                    v = ""
                else:
                    try:
                        x = raw.decode()
                        if x.isprintable(): v = x
                        else: raise ValueError
                    except Exception:
                        try:
                            n = _decode(raw)
                            v = n if n else raw.hex()
                        except Exception:
                            v = raw.hex()
            else:
                raise ValueError(f"unsupported wire type {wt}")
            if fn in out:
                if not isinstance(out[fn], list):
                    out[fn] = [out[fn]]
                out[fn].append(v)
            else:
                out[fn] = v
        return out

    def _decode_bin(b):
        p = 8
        def s16():
            nonlocal p
            l = struct.unpack(">H", b[p:p + 2])[0]; p += 2
            v = b[p:p + l].decode(errors="ignore"); p += l
            return v
        d = {"type": "BIN", "uuid": s16(), "device42": s16(), "dev_chat": s16(), "uid": s16()}
        p += 4; d["session"] = struct.unpack(">H", b[p:p + 2])[0]; p += 2
        d["local_ip"] = s16(); d["server_ip"] = s16()
        p += 2; d["port"] = struct.unpack(">H", b[p:p + 2])[0]; p += 2
        d["stamp"] = struct.unpack(">I", b[p:p + 4])[0]
        return d

    async def rx(reader, t=None):
        t = t or timeout
        hdr = await asyncio.wait_for(reader.readexactly(4), t)
        n = struct.unpack(">I", hdr)[0]
        if n == 0 or n > 65535:
            raise ValueError(f"bad response length: {n}")
        body = await asyncio.wait_for(reader.readexactly(n), t)
        return _decode_bin(body) if body[:4] == b"\xfe\xff\xff\x7f" else _decode(body)

    async def tx(writer, pkt, name):
        writer.write(pkt[:4]); await writer.drain()
        writer.write(pkt[4:]); await writer.drain()
        print(f"[VOICE2] TX {name} ({len(pkt)}B)")

    now_stamp = lambda: int(time.time() * 1000) & 0xFFFFFFFF

    writer = None
    pump_task = None
    ping_task = None
    udp = None
    events = []

    try:
        print(f"[VOICE2] Connecting {ip}:{port} | chat_id={chat_id} | uid={uid}")
        reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, int(port)), timeout)

        await tx(writer, built_voice_auth_packet(chat_id, uid, region), "AUTH(type 7)")
        auth = await rx(reader)
        st_obj = auth.get(1) if isinstance(auth.get(1), dict) else {}
        auth_status = st_obj.get(2)
        session = auth.get(3)
        udp_port = auth.get(2)
        if not isinstance(session, int) or not isinstance(udp_port, int):
            print(f"[VOICE2] Invalid AUTH response: {auth}")
            return
        print(f"[VOICE2] status={auth_status} session={session} udp_port={udp_port}")

        async def pump():
            try:
                while True:
                    ev = await rx(reader, 30)
                    events.append(ev)
                    if isinstance(ev, dict):
                        if ev.get("type") == "BIN":
                            print(f"[VOICE2] RX Peer BIN uid={ev.get('uid')} sess={ev.get('session')} dev={ev.get('dev_chat')}")
                        else:
                            f1 = ev.get(1) if isinstance(ev.get(1), dict) else ev.get(1)
                            print(f"[VOICE2] RX TCP cmd={f1} keys={list(ev.keys())}")
            except (asyncio.CancelledError, asyncio.IncompleteReadError, asyncio.TimeoutError):
                pass
            except Exception as e:
                print(f"[VOICE2] Reader error: {e}")

        pump_task = asyncio.create_task(pump())

        def seen(typ):
            return any(isinstance(e, dict) and isinstance(e.get(1), dict) and e[1].get(1) == typ for e in events)

        async def wait_type(typ, t):
            end = time.time() + t
            while time.time() < end:
                if seen(typ): return True
                await asyncio.sleep(0.05)
            return False

        await tx(writer, built_voice_ping_packet(session, region), "PING(type 9)")
        await asyncio.sleep(0.1)
        await tx(writer, built_voice_bin_packet(session, uid, chat_id, ip, int(port), now_stamp(), region), "BIN(#8)")

        udp = VoiceUDP(ip, udp_port, session, idle_silence=True)
        await udp.hello()
        await asyncio.sleep(0.5)

        burst = (
            built_voice_type30_packet(session, chat_id, value=udp.start_ts, region=region)
            + built_voice_join_batch(session, uid, chat_id, region)
            + built_voice_all_packet(session, chat_id, region)
        )
        await tx(writer, burst, "0x1e + JOIN x3 + ALL")

        udp.start_stream()
        bot._active_voice_client = udp

        ok_1f = await wait_type(0x1F, 4.0)
        ok_24 = await wait_type(0x24, 4.0)
        ok_38 = await wait_type(0x38, 4.0)
        print(f"[VOICE2] Ready acks: 0x1f={ok_1f} 0x24={ok_24} 0x38={ok_38}")
        await tx(writer, built_voice_bin_packet(session, uid, chat_id, ip, int(port), now_stamp(), region), "BIN(#13)")
        udp.ready = True

        if audio_file:
            await bot._play_file_into_udp(audio_file, cleanup=cleanup)

        print("[VOICE2] Voice active! Keep-alive PING running (5s).")

        async def ping_loop():
            try:
                while not writer.is_closing():
                    await asyncio.sleep(5)
                    await tx(writer, built_voice_ping_packet(session, region), "PING(type 9)")
            except asyncio.CancelledError:
                pass
            except Exception as e:
                print(f"[VOICE2] Ping error: {e}")

        ping_task = asyncio.create_task(ping_loop())
        while not pump_task.done():
            await asyncio.sleep(1)
        print("[VOICE2] Voice TCP connection closed by server.")

    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"[VOICE2] Error: {e}")
    finally:
        if ping_task:
            ping_task.cancel()
        if udp:
            if bot._active_voice_client is udp:
                bot._active_voice_client = None
            await udp.stop()
        if pump_task:
            pump_task.cancel()
        if writer:
            writer.close()
            try: await writer.wait_closed()
            except Exception: pass
        bot.busy = False


def trigger_music_pipeline(bot, gvoice_room_id, gvoice_squad_id, audio_file="s1.mp3", cleanup=False):
    async def _run():
        region = str(getattr(bot, "region", "BD") or "BD").upper()
        chat_id = str(gvoice_room_id)
        for _pfx in ("VN_", "BB_", "IDC1_", f"{region}_"):
            if chat_id.startswith(_pfx):
                chat_id = chat_id[len(_pfx):]
                break
        res = await send_voice_server(chat_id, region)
        if not res or not isinstance(res.get(1), str) or not isinstance(res.get(2), int):
            print("[VOICE] Failed to get voice server redirect")
            bot.busy = False
            return
        if bot.room_id is None:      # এর মধ্যে leave করলে
            return
        await bot._stop_voice_session()
        bot._voice_task = asyncio.create_task(
            run_voice_session(bot, res[1], res[2], chat_id, bot.account_uid, audio_file=audio_file, cleanup=cleanup)
        )

    if bot._main_loop and bot._main_loop.is_running():
        asyncio.run_coroutine_threadsafe(_run(), bot._main_loop)
    else:
        asyncio.create_task(_run())


class MusicPlayer:
    def __init__(self):
        self.region = "BD"
        self.account_uid = 0
        self.busy = False
        self._active_voice_client = None
        self._voice_task = None
        self._main_loop = None
        self.room_id = None
        self.playlist, self.index = _load_playlist()   # restart এর পরেও প্লেলিস্ট ফিরে আসবে
        self.loop_all = False
        self.searches: Dict[str, List[Dict]] = {}   # owner -> সার্চের ফলাফল
        self._gen = 0          # পুরোনো ডাউনলোড বাতিল করার জন্য
        self._playing = False
        self._stopped = False
        self._loading = False
        self._monitor = None
        self._say = None
        self._tasks = set()
        self._greet_task = None
        self._greet_pending = False

    def _spawn(self, coro):
        t = asyncio.create_task(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)
        return t

    async def say(self, text):
        if self._say:
            try:
                await self._say(text)
            except Exception as e:
                print(f"[MUSIC] chat send error: {e}")

    def voice_on(self):
        return bool(self._active_voice_client and self._active_voice_client.is_running)

    # ── Playlist / cache helpers ────────────────────────────────
    def _save_playlist(self):
        try:
            tmp = PLAYLIST_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"playlist": self.playlist, "index": self.index}, f, ensure_ascii=False)
            os.replace(tmp, PLAYLIST_FILE)
        except Exception as e:
            print(f"[MUSIC] playlist save error: {e}")

    def has_search(self, owner) -> bool:
        return owner in self.searches

    def _find_url(self, url):
        for i, s in enumerate(self.playlist):
            if s.get("url") == url:
                return i
        return None

    def _trim_cache(self):
        try:
            files = [os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR) if f.endswith(".mp3")]
            files.sort(key=os.path.getmtime, reverse=True)
            for old in files[MAX_CACHE_FILES:]:
                os.remove(old)
        except Exception:
            pass

    async def _get_track(self, song):
        """(path, error_text) রিটার্ন করে। আগে cache দেখে, না থাকলে download (২ বার চেষ্টা)।"""
        dur = song.get("duration_sec") or 0
        if dur and dur > MAX_SECONDS:
            return None, "[FF0000]১৫ মিনিটের বেশি! "
        os.makedirs(CACHE_DIR, exist_ok=True)
        path = os.path.join(CACHE_DIR, f"{_video_id(song['url'])}.mp3")
        if _file_ok(path):
            os.utime(path)                       # cache কে সাম্প্রতিক করে রাখে
            return path, None
        if not shutil.which("ffmpeg"):
            print("[MUSIC] ffmpeg installed নেই")
            return None, "[FF0000]ffmpeg নেই! "
        err = ""
        for attempt in range(2):
            tmp = tempfile.mkdtemp(prefix="dl_", dir=CACHE_DIR)
            try:
                code, _, err = await self._ytdlp(*_ytdlp_args(os.path.join(tmp, "track.%(ext)s"), song["url"], attempt))
                out = os.path.join(tmp, "track.mp3")
                if code == 0 and _file_ok(out):
                    shutil.move(out, path)
                    self._trim_cache()
                    return path, None
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            print(f"[MUSIC] download attempt {attempt + 1} failed: {err[-300:]}")
            await asyncio.sleep(2)
        if "sign in" in err.lower() or "not a bot" in err.lower():
            print("[MUSIC] YouTube bot-check: YTDLP_COOKIES env var সেট করুন")
        return None, ""

    # ── Invite / sticker / clip voice ───────────────────────────
    async def _stop_voice_session(self):
        task, self._voice_task = self._voice_task, None
        if task and not task.done():
            task.cancel()
            try:
                await task
            except BaseException:
                pass
        if self._active_voice_client:
            await self._active_voice_client.stop()
            self._active_voice_client = None

    async def on_squad_packet(self, packet_json, bot_uid, region):
        """Online TCP এর 0500 প্যাকেট থেকে voice room বের করে UDP চালু করে।"""
        try:
            if packet_json.get("4", {}).get("data") == 3:
                return
            f5 = packet_json.get("5", {}).get("data", {})
            if not isinstance(f5, dict) or "1" not in f5:
                return
            for key in ("17", "14", "31", "33"):
                val = f5.get(key, {})
                val = val.get("data") if isinstance(val, dict) else None
                if not isinstance(val, (int, str)):
                    continue
                room = str(val)
                for p in ("VN_", "BB_", "IDC1_", f"{str(region or 'BD').upper()}_"):
                    if room.startswith(p):
                        room = room[len(p):]
                        break
                if not re.fullmatch(r"\d+(_\d+)*", room) or len(room) < 6:
                    continue
                if room == self.room_id and (self.busy or self.voice_on()):
                    return
                self.account_uid = int(bot_uid)
                self.region = str(region or "BD").upper()
                self.room_id = room
                self.busy = True
                self._main_loop = asyncio.get_running_loop()
                print(f"[MUSIC] Voice room: {room}")
                trigger_music_pipeline(self, room, None, audio_file="ready")
                return
        except Exception as e:
            print(f"[MUSIC] squad packet error: {e}")

    async def _play_file_into_udp(self, audio_file: str, cleanup: bool = False):
        # voice session রেডি হলে run_voice_session এটা কল করে
        if self._greet_pending:      # ইনভাইট ভয়েস আগে বাজবে
            return True
        if self._stopped:
            return True
        if 0 <= self.index < len(self.playlist):
            self._spawn(self.play(self.index))      # ping loop যেন আটকে না যায়
        else:
            self._spawn(self._queue_file(DEFAULT_TRACK, self._gen))

    async def _queue_file(self, path, gen):
        frames = await opus_frames_from_file(path)
        if not frames or gen != self._gen or not self.voice_on():
            return False
        self._active_voice_client.queue[:] = frames
        self._playing = True
        if not self._monitor or self._monitor.done():
            self._monitor = self._spawn(self._watch())
        return True

    async def _watch(self):
        """গান শেষ হলে প্লেলিস্টের পরেরটা বাজাবে।"""
        while self.voice_on():
            await asyncio.sleep(1)
            if self._playing and self.voice_on() and not self._active_voice_client.queue:
                self._playing = False
                nxt = self.index + 1
                if nxt >= len(self.playlist) and self.loop_all and self.playlist:
                    nxt = 0
                if 0 <= nxt < len(self.playlist):
                    self._spawn(self.play(nxt))

    # ── Invite voice ────────────────────────────────────────────
    def on_invite(self):
        """প্রতিবার ইনভাইটে invite.mp3 একবার বাজাবে।"""
        if not os.path.exists(INVITE_TRACK):
            print("[INVITE] invite.mp3 পাওয়া যায়নি")
            return
        self._cancel_greet()
        self._greet_pending = True
        self._greet_task = self._spawn(self._greet())

    def _cancel_greet(self):
        if self._greet_task and not self._greet_task.done():
            self._greet_task.cancel()
        self._greet_task = None
        self._greet_pending = False

    async def _greet(self):
        me = asyncio.current_task()
        try:
            frames = await opus_frames_from_file(INVITE_TRACK)
            if not frames:
                return
            await asyncio.sleep(0.3)
            played_on = None
            start = time.monotonic()
            while time.monotonic() - start < 30:
                c = self._active_voice_client
                if c and c.is_running and getattr(c, "ready", False):
                    if c is not played_on:          # নতুন voice room হলে সেখানে আবার শুরু
                        self._halt()                # চলমান গান থামবে
                        c.queue[:] = frames
                        played_on = c
                        print(f"[INVITE] invite voice বাজছে ({time.monotonic() - start:.1f}s)")
                    elif not c.queue and time.monotonic() - start > 5:
                        break
                await asyncio.sleep(0.1)
            if not played_on:
                print("[INVITE] voice চালু হয়নি")
        finally:
            if self._greet_task is me:
                self._greet_pending = False

    # ── Sticker voice ───────────────────────────────────────────
    def on_sticker(self):
        """স্টিকার এলেই gorib.mp3 সাথে সাথে বাজাবে।"""
        self._spawn(self._play_clip(STICKER_TRACK))

    def on_emote(self):
        """নম্বর দিয়ে ইমোট দিলেই fa.mp3 সাথে সাথে বাজাবে।"""
        self._spawn(self._play_clip(EMOTE_TRACK))

    def on_title(self):
        """টাইটেল শো করলেই title.mp3 বাজাবে।"""
        self._spawn(self._play_clip(TITLE_TRACK))

    def on_noob(self):
        """noob কমান্ড দিলেই noob.mp3 বাজাবে।"""
        self._spawn(self._play_clip(NOOB_TRACK))

    def on_help(self):
        """help মেনু চাইলেই help.mp3 বাজাবে।"""
        self._spawn(self._play_clip(HELP_TRACK))

    async def _play_clip(self, path):
        if not os.path.exists(path):
            print(f"[CLIP] {os.path.basename(path)} পাওয়া যায়নি")
            return
        if not self.voice_on():
            return
        mtime = os.path.getmtime(path)
        cache = self.__dict__.setdefault("_clip_cache", {})
        if path not in cache or cache[path][0] != mtime:   # একবারই convert
            cache[path] = (mtime, await opus_frames_from_file(path))
        frames = cache[path][1]
        if frames and self.voice_on():
            self._halt()                                   # চলমান গান থামবে
            self._active_voice_client.queue[:] = frames

    def _halt(self):
        self._gen += 1
        self._playing = False
        self._loading = False
        if self._active_voice_client:
            self._active_voice_client.stop_audio()

    async def stop_all(self):
        """leave / kick / refresh হলে voice বন্ধ (প্লেলিস্ট থেকে যাবে)।"""
        self._cancel_greet()
        self._halt()
        self.room_id = None
        self.busy = False
        self._stopped = False
        await self._stop_voice_session()

    # ── YouTube ─────────────────────────────────────────────────
    async def _ytdlp(self, *args):
        proc = await asyncio.create_subprocess_exec(
            shutil.which("yt-dlp") or "yt-dlp", *args,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        out, err = await proc.communicate()
        return proc.returncode, out.decode("utf-8", "ignore"), err.decode("utf-8", "ignore")

    async def search(self, query, owner):
        try:
            _, out, _ = await self._ytdlp(f"ytsearch5:{query}", "--dump-json", "--flat-playlist")
            results = []
            for line in out.splitlines():
                try:
                    d = json.loads(line)
                    results.append({"title": d.get("title") or "Unknown",
                                    "url": f"https://www.youtube.com/watch?v={d['id']}",
                                    "duration": d.get("duration_string") or "?",
                                    "duration_sec": d.get("duration") or 0})
                except Exception:
                    pass
        except Exception as e:
            print(f"[MUSIC] search error: {e}")
            results = []
        if not results:
            await self.say("[FF0000]No results found. (yt-dlp check করুন)")
            return
        self.searches[owner] = results          # নতুন সার্চ হলে আগের ফলাফল বদলে যায়
        lines = ["[FFFF00]Search:"]
        for i, r in enumerate(results):
            lines.append(f"[FFFFFF]/{SEARCH_LABELS[i]} [00FFFF]{_clean_track_title(r['title'], 24)} [AAAAAA]({r['duration']})")
        lines.append("[00FF00]Select: /a - /e")
        await self.say("\n".join(lines))

    async def play(self, idx):
        if not 0 <= idx < len(self.playlist):
            await self.say(f"[FF0000]Invalid number! Total: {len(self.playlist)}")
            return
        self._halt()
        gen = self._gen
        self.index, self._stopped = idx, False
        self._save_playlist()
        song = self.playlist[idx]
        title = _clean_track_title(song["title"], 28)
        if not self.voice_on():
            await self.say("[FFFF00]Saved to playlist! /join <code> দিন বা বটকে invite করুন।")
            return
        await self.say(f"[00FF00]Loading: [00FFFF]{title}")
        self._loading = True
        try:
            path, fail_text = await self._get_track(song)
            if gen != self._gen:
                return
            if path and await self._queue_file(path, gen):
                await self.say(f"[00FF00]Now playing: [00FFFF]{title}")
            elif gen == self._gen:
                await self.say(f"{fail_text or '[FF0000]Download failed! '}/next দিন।")
        except Exception as e:
            print(f"[MUSIC] play error: {e}")
            await self.say("[FF0000]Playback error!")
        finally:
            if gen == self._gen:
                self._loading = False

    def _list_text(self):
        if not self.playlist:
            return "[FFFF00]Playlist empty! Use /search <song>"
        start = max(0, min(self.index - 3, len(self.playlist) - 8))
        lines = [f"[FFFF00]Playlist ({len(self.playlist)}) Loop: {'ON' if self.loop_all else 'OFF'}"]
        for i in range(start, min(start + 8, len(self.playlist))):
            mark = "[00FF00]> " if i == self.index else "[FFFFFF]"
            lines.append(f"{mark}{i+1}. [00FFFF]{_clean_track_title(self.playlist[i]['title'], 22)}")
        return "\n".join(lines)

    # ── Commands ────────────────────────────────────────────────
    async def handle_command(self, text, owner, send):
        """music command হলে True, না হলে False (বাকি বট আগের মতোই চলবে)।"""
        cmd = text.strip()
        word, _, arg = cmd.partition(" ")
        word, arg = word.lower(), arg.strip()
        names = ("/mhelp", "/search", "/play", "/stop", "/next", "/prev",
                 "/playlist", "/pdel", "/clear", "/loop")
        pick_idx = PICK_CMDS.get(word) if not arg else None
        pick = pick_idx is not None and owner in self.searches
        if not pick and word not in names:
            return False
        if word == "/stop" and arg:          # "/stop <uid>", "/stop msg" ইত্যাদি আগের মতো
            return False
        self._say = send

        if pick:
            results = self.searches[owner]   # search মোছা হয় না, তাই বারবার /a চাপলে একই গান
            if pick_idx >= len(results):
                await self.say("[FF0000]Invalid selection.")
                return True
            song = results[pick_idx]
            idx = self._find_url(song["url"])
            if idx is not None:              # আগে যোগ হওয়া গান → আবার চাপলে একই গান, duplicate না
                self._spawn(self.play(idx))
            elif len(self.playlist) >= MAX_PLAYLIST:
                await self.say("[FF0000]Playlist full! /clear দিন।")
            else:
                self.playlist.append(dict(song))
                self._save_playlist()
                if self._playing or self._loading:
                    await self.say(f"[00FF00]Added #{len(self.playlist)}: [00FFFF]"
                                   f"{_clean_track_title(song['title'], 28)}")
                else:
                    self._spawn(self.play(len(self.playlist) - 1))
        elif word == "/mhelp":
            await self.say("[FFFF00]Music Commands:\n[00FF00]/search <song>\n/a /b /c /d /e (search pick)\n"
                           "/play [num]\n/stop\n/next  /prev\n/playlist\n/pdel <num>\n/clear\n/loop")
        elif word == "/search":
            if not arg:
                await self.say("[FFFF00]Usage: /search <song name>")
            else:
                await self.say(f"[00FFFF]Searching: {arg}...")
                self._spawn(self.search(arg, owner))
        elif word == "/play":
            if arg.isdigit():
                self._spawn(self.play(int(arg) - 1))
            elif self.playlist:
                self._spawn(self.play(max(self.index, 0)))
            elif self.voice_on():
                self._halt()
                self._stopped = False
                if await self._queue_file(DEFAULT_TRACK, self._gen):
                    await self.say("[00FF00]Now playing: [00FFFF]Default Track")
            else:
                await self.say("[FFFF00]Playlist empty! Use /search <song>")
        elif word == "/stop":
            self._halt()
            self._stopped = True
            await self.say("[FF0000]Music stopped.")
        elif word in ("/next", "/prev"):
            if not self.playlist:
                await self.say(self._list_text())
            else:
                step = 1 if word == "/next" else -1
                self._spawn(self.play((self.index + step) % len(self.playlist)))
        elif word == "/playlist":
            await self.say(self._list_text())
        elif word == "/pdel":
            n = int(arg) - 1 if arg.isdigit() else -1
            if not 0 <= n < len(self.playlist):
                await self.say("[FF0000]Usage: /pdel <number>")
            else:
                song = self.playlist.pop(n)
                if n == self.index:
                    self._halt()
                    self.index = n - 1
                elif n < self.index:
                    self.index -= 1
                self._save_playlist()
                await self.say(f"[00FF00]Removed: {_clean_track_title(song['title'], 28)}")
        elif word == "/clear":
            self._halt()
            self.playlist.clear()
            self.index = -1
            self._save_playlist()
            await self.say("[00FF00]Playlist cleared.")
        elif word == "/loop":
            self.loop_all = not self.loop_all
            await self.say(f"[00FF00]Loop: {'ON' if self.loop_all else 'OFF'}")
        return True


music = MusicPlayer()
