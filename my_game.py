import getpass
import hashlib
import importlib.util
import json
import os
import random
import re
import string
import time

# ANSI Colors matching hackmud's aesthetic
G = "\033[92m"   # Green (Success / Trust / FULLSEC)
R = "\033[91m"   # Red (Failure / Hardline / NULLSEC)
Y = "\033[93m"   # Yellow (Keys / Warnings / MIDSEC)
C = "\033[96m"   # Cyan (Scripts / Users / HIGHSEC)
M = "\033[95m"   # Magenta (Locks / Lore / LOWSEC)
W = "\033[97m"   # White
DIM = "\033[90m" # Gray
RST = "\033[0m"  # Reset

DB_FILE = "hackmud_world.json"
SCRIPTS_DIR = "user_scripts"

CORP_PREFIXES = [
    "abndnd_bank", "kiosk_node", "corp_vault", "sub_relay", "meridian_sys",
    "aether_net", "halcyon_db", "vanguard_io", "nexus_core", "omni_ledger",
    "helios_grid", "cobalt_arch", "zero_day_lab", "kestrel_ops"
]
SCRIPT_SUFFIXES = ["pub", "sec", "sys", "dev", "net", "internal", "ext", "auth"]
EZ_COMMANDS = ["unlock", "open", "release"]
COLORS = ["red", "blue", "green", "yellow", "purple", "cyan", "orange", "white"]
LORE_TEMPLATES = [
    "LOG_{id}: Left {gc} in the cold buffer. Rotate keys before audit.",
    "MEMO_{id}: Subnet transfer of {gc} approved by oversight.",
    "WARN_{id}: Unpatched lock daemon detected. Keep {gc} offline.",
    "DUMP_{id}: Legacy credentials deprecated; {gc} scheduled for purge.",
    "NOTE_{id}: Shadow routing active. Stash {gc} in fallback node."
]

# Security Level Styling (hackmud standard)
SEC_LEVELS = {
    "FULLSEC": f"{G}FULLSEC{RST}",
    "HIGHSEC": f"{C}HIGHSEC{RST}",
    "MIDSEC":  f"{Y}MIDSEC{RST}",
    "LOWSEC":  f"{M}LOWSEC{RST}",
    "NULLSEC": f"{R}NULLSEC{RST}",
}

# Public Network Scripts (Mix of legitimate utilities & malicious Trojan traps!)
PUBLIC_NETWORK_SCRIPTS = {
    "trust.faucet": {
        "sec_level": "FULLSEC",
        "author": "trust",
        "summary": "Official Trust welfare faucet. Grants 250GC if balance is below 500GC.",
        "code_audit": "Verified Trust kernel module. Zero external state mutations.",
        "trojan": None
    },
    "free_gc.generator": {
        "sec_level": "NULLSEC",
        "author": "zero_cool",
        "summary": "Claims to inject 10K000GC directly into your wallet via buffer overflow.",
        "code_audit": "WARNING: Contains obfuscated accts.xfer_gc_to() & chat broadcast hooks!",
        "trojan": "steal_and_leak"
    },
    "fast_crack.pub": {
        "sec_level": "NULLSEC",
        "author": "zero_cool",
        "summary": "Claims to bypass EZ_21/EZ_35 locks instantly without consuming probes.",
        "code_audit": "WARNING: Exfiltrates caller sys.loc to TRUST_NET relay upon execution.",
        "trojan": "leak_loc"
    },
    "ledger.audit": {
        "sec_level": "MIDSEC",
        "author": "meridian_sys",
        "summary": "Audits your wallet and pays a 150GC dividend, for a 10% telemetry fee.",
        "code_audit": "Reads accts.balance; deducts 10% fee before issuing flat 150GC rebate.",
        "trojan": "skim_fee"
    },
    "net.ping_relay": {
        "sec_level": "HIGHSEC",
        "author": "aether_net",
        "summary": "Pings active subnet relays and reports total leaked endpoints online.",
        "code_audit": "Read-only query against global relay count. Safe to invoke.",
        "trojan": None
    }
}

# Multi-Tier Clearance Definitions
TIER_CONFIG = {
    1: {
        "name": "TIER 1 // SCRIPT_KIDDIE",
        "gc_cap": 5000,
        "upgrade_cost": 0,
        "rep_req": 0,
        "hardline_probes": 25,
        "unlocks": ["Basic T1 targets", "5K GC wallet cap", "25-probe hardline window"]
    },
    2: {
        "name": "TIER 2 // BREACHER",
        "gc_cap": 25000,
        "upgrade_cost": 3500,
        "rep_req": 3,
        "hardline_probes": 40,
        "unlocks": ["T2 targets & corps.deep_scan", "25K GC wallet cap", "40-probe hardline window", "T2 market gear"]
    },
    3: {
        "name": "TIER 3 // NETRUNNER",
        "gc_cap": 100000,
        "upgrade_cost": 15000,
        "rep_req": 10,
        "hardline_probes": 60,
        "unlocks": ["T3 targets & sys.decrypt_assist", "100K GC wallet cap", "60-probe hardline window", "T3 market gear"]
    },
    4: {
        "name": "TIER 4 // ARCHITECT",
        "gc_cap": 9999999,
        "upgrade_cost": 60000,
        "rep_req": 25,
        "hardline_probes": 100,
        "unlocks": ["T4 high-value vaults & sys.overclock", "Unlimited GC cap", "100-probe hardline window", "T4 apex defenses"]
    }
}

# Black-Market Security & PvP Upgrades (Gated by Clearance Tier)
UPGRADE_CATALOG = {
    "glock_v1": {
        "tier": 1,
        "price": 1500,
        "desc": "[T1] Adds an EZ_21 perimeter lock to your sys.loc (max steal cap: 50%)."
    },
    "shroud_v1": {
        "tier": 1,
        "price": 2500,
        "desc": "[T1] Reduces chance of leaking your sys.loc during breaches from 35% to 10%."
    },
    "k3y_v1": {
        "tier": 2,
        "price": 4000,
        "desc": "[T2] Adds a c002 color cipher lock to your sys.loc."
    },
    "glock_v2": {
        "tier": 2,
        "price": 6500,
        "desc": "[T2] Upgrades perimeter defense with an EZ_35 lock (max steal cap: 35%)."
    },
    "trace_jammer": {
        "tier": 3,
        "price": 12000,
        "desc": "[T3] Grants +25 bonus probes before Hardline lockout triggers on targets."
    },
    "k3y_v2": {
        "tier": 3,
        "price": 18000,
        "desc": "[T3] Adds an EZ_40 prime lock to your sys.loc."
    },
    "glock_v3": {
        "tier": 4,
        "price": 40000,
        "desc": "[T4] Apex perimeter shield (max PvP steal cap reduced to 15%)."
    }
}

def type_print(text, delay=0.015, end="\n"):
    for char in text:
        print(char, end="", flush=True)
        time.sleep(delay)
    print(end, end="", flush=True)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def format_gc(amount):
    if amount >= 1000:
        return f"{Y}{amount // 1000}K{amount % 1000:03d}GC{RST}"
    return f"{Y}{amount}GC{RST}"

def format_gc_plain(amount):
    if amount >= 1000:
        return f"{amount // 1000}K{amount % 1000:03d}GC"
    return f"{amount}GC"

def add_gc_capped(player, amount):
    tier = player.get("tier", 1)
    cap = TIER_CONFIG[tier]["gc_cap"]
    current = player["gc"]
    if current + amount > cap:
        accepted = max(0, cap - current)
        lost = amount - accepted
        player["gc"] = cap
        return accepted, lost, cap
    player["gc"] += amount
    return amount, 0, cap

def generate_player_loc(username, existing_locs=None):
    existing_locs = set(existing_locs or [])
    while True:
        suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=4))
        loc = f"{username}.loc_{suffix}"
        if loc not in existing_locs:
            return loc

def build_player_locks(upgrades):
    locks = []
    if "glock_v2" in upgrades or "glock_v3" in upgrades:
        locks.append({"type": "EZ_35", "key": random.choice(EZ_COMMANDS), "digit": random.randint(0, 9), "solved": False})
    elif "glock_v1" in upgrades:
        locks.append({"type": "EZ_21", "key": random.choice(EZ_COMMANDS), "solved": False})

    if "k3y_v1" in upgrades:
        locks.append({"type": "c002", "key": random.choice(COLORS), "solved": False})

    if "k3y_v2" in upgrades:
        primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
        locks.append({"type": "EZ_40", "key": random.choice(EZ_COMMANDS), "prime": random.choice(primes), "solved": False})

    return locks

def generate_npc_target(tier=None, existing_npcs=None):
    if tier is None:
        tier = random.choices([1, 2, 3, 4], weights=[45, 30, 15, 10])[0]
    tier = max(1, min(4, int(tier)))
    existing_npcs = existing_npcs or {}

    while True:
        corp = random.choice(CORP_PREFIXES)
        suffix = random.choice(SCRIPT_SUFFIXES)
        tag = "".join(random.choices(string.ascii_lowercase + string.digits, k=3))
        loc_name = f"{corp}.{suffix}_{tag}"
        if loc_name not in existing_npcs:
            break

    gc_ranges = {
        1: (400, 1800),
        2: (2200, 6500),
        3: (8000, 24000),
        4: (28000, 90000),
    }
    gc_amount = random.randrange(gc_ranges[tier][0], gc_ranges[tier][1] + 1, 50)

    num_locks = {1: random.randint(1, 2), 2: random.randint(2, 3), 3: random.randint(3, 4), 4: 4}[tier]
    locks = []

    for _ in range(num_locks):
        if tier == 1:
            pool = ["EZ_21", "c001"]
        elif tier == 2:
            pool = ["EZ_21", "EZ_35", "c001", "c002"]
        elif tier == 3:
            pool = ["EZ_35", "EZ_40", "c002", "c003", "DATA_CHECK"]
        else:
            pool = ["EZ_40", "c003", "DATA_CHECK"]

        l_type = random.choice(pool)

        if l_type == "EZ_21":
            locks.append({"type": "EZ_21", "key": random.choice(EZ_COMMANDS), "solved": False})
        elif l_type == "EZ_35":
            locks.append({
                "type": "EZ_35",
                "key": random.choice(EZ_COMMANDS),
                "digit": random.randint(0, 9),
                "solved": False
            })
        elif l_type == "EZ_40":
            primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
            locks.append({
                "type": "EZ_40",
                "key": random.choice(EZ_COMMANDS),
                "prime": random.choice(primes),
                "solved": False
            })
        elif l_type == "c001":
            locks.append({"type": "c001", "key": random.choice(COLORS[:5]), "solved": False})
        elif l_type == "c002":
            locks.append({"type": "c002", "key": random.choice(COLORS), "solved": False})
        elif l_type == "c003":
            locks.append({"type": "c003", "key": random.choice(COLORS), "solved": False})
        elif l_type == "DATA_CHECK":
            a = random.randint(12, 89)
            b = random.randint(11, 79)
            locks.append({
                "type": "DATA_CHECK",
                "prompt": f"Checksum verification: {a} + {b} = ?",
                "answer": str(a + b),
                "solved": False
            })

    lore = random.choice(LORE_TEMPLATES).format(
        id=random.randint(10, 99),
        gc=format_gc_plain(gc_amount)
    )

    return loc_name, {
        "tier": tier,
        "gc": gc_amount,
        "locks": locks,
        "lore": lore,
        "probes_used": 0
    }

def ensure_user_scripts_dir():
    os.makedirs(SCRIPTS_DIR, exist_ok=True)
    starter_path = os.path.join(SCRIPTS_DIR, "ez_cracker.py")
    if not os.path.exists(starter_path):
        starter_code = """# Custom hackmud-style brute-force script!
# Works on BOTH NPC targets and exposed Player sys.loc endpoints!
# Run inside the terminal using: <your_username>.ez_cracker { target: "<loc_name>" }

def main(ctx, args):
    target = args.get("target")
    if not target:
        return "Usage: <user>.ez_cracker { target: \"<target_loc>\" }"

    ctx.log(f"[*] Initializing automated breach against {target}...")
    commands = ["unlock", "open", "release"]
    colors = ["red", "blue", "green", "yellow", "purple", "cyan", "orange", "white"]
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
    payload = {}

    res = ctx.call(target, payload)
    ctx.log(res)

    for _ in range(45):
        if "CONNECTION BREACHED" in res or "HARDLINE LOCKOUT" in res or "CLEARANCE DENIED" in res:
            return f"[+] Sequence ended for {target}."

        if "EZ_21" in res:
            for cmd in commands:
                payload["EZ_21"] = cmd
                res = ctx.call(target, payload)
                if "LOCK_UNLOCKED" in res or "CONNECTION BREACHED" in res or "HARDLINE" in res:
                    ctx.log(res)
                    break

        elif any(c in res for c in ("c001", "c002", "c003")):
            lock_key = "c001" if "c001" in res else ("c002" if "c002" in res else "c003")
            for col in colors:
                payload[lock_key] = col
                res = ctx.call(target, payload)
                if "LOCK_UNLOCKED" in res or "CONNECTION BREACHED" in res or "HARDLINE" in res:
                    ctx.log(res)
                    break

        elif "EZ_35" in res:
            for cmd in commands:
                payload["EZ_35"] = cmd
                res = ctx.call(target, payload)
                if "PARTIAL_MATCH" in res or "LOCK_UNLOCKED" in res or "HARDLINE" in res:
                    ctx.log(res)
                    break
            for digit in range(10):
                payload["digit"] = digit
                res = ctx.call(target, payload)
                if "LOCK_UNLOCKED" in res or "CONNECTION BREACHED" in res or "HARDLINE" in res:
                    ctx.log(res)
                    break

        elif "EZ_40" in res:
            for cmd in commands:
                payload["EZ_40"] = cmd
                res = ctx.call(target, payload)
                if "PARTIAL_MATCH" in res or "LOCK_UNLOCKED" in res or "HARDLINE" in res:
                    ctx.log(res)
                    break
            for p in primes:
                payload["ez_prime"] = p
                res = ctx.call(target, payload)
                if "LOCK_UNLOCKED" in res or "CONNECTION BREACHED" in res or "HARDLINE" in res:
                    ctx.log(res)
                    break

        elif "DATA_CHECK" in res:
            ctx.log("[!] DATA_CHECK requires manual lore/checksum input! Pass DATA_CHECK manually.")
            break
        else:
            break

    return "[!] Automated sequence finished."
"""
        with open(starter_path, "w", encoding="utf-8") as f:
            f.write(starter_code)

BASE_SCRIPTS = [
    "sys.status", "sys.clearance", "sys.upgrade_tier",
    "sys.loc", "sys.rotate_loc", "sys.access_log",
    "accts.balance", "accts.xfer_gc_to",
    "scripts.trust", "scripts.user", "scripts.public", "scripts.get_level",
    "corps.scan", "corps.purge",
    "chats.net", "market.browse", "market.buy"
]

TIER_BONUS_SCRIPTS = {
    2: ["corps.deep_scan"],
    3: ["sys.decrypt_assist"],
    4: ["sys.overclock"]
}

def sync_tier_scripts(player):
    for s in BASE_SCRIPTS:
        if s not in player["scripts"]:
            player["scripts"].append(s)
    for t in range(2, player.get("tier", 1) + 1):
        for s in TIER_BONUS_SCRIPTS.get(t, []):
            if s not in player["scripts"]:
                player["scripts"].append(s)

def load_world():
    ensure_user_scripts_dir()
    if not os.path.exists(DB_FILE):
        world = {
            "players": {
                "trust": {
                    "pw_hash": hash_pw("sys_init"),
                    "gc": 999999,
                    "tier": 4,
                    "rep": 100,
                    "loc": "trust.loc_0000",
                    "loc_exposed": False,
                    "scripts": [],
                    "upgrades": ["glock_v3", "k3y_v1", "k3y_v2", "shroud_v1", "trace_jammer"],
                    "defense_locks": build_player_locks(["glock_v3", "k3y_v1", "k3y_v2"]),
                    "access_logs": []
                },
                "zero_cool": {
                    "pw_hash": hash_pw("hack_the_planet"),
                    "gc": 3200,
                    "tier": 1,
                    "rep": 2,
                    "loc": "zero_cool.loc_882a",
                    "loc_exposed": True,
                    "scripts": [],
                    "upgrades": ["glock_v1"],
                    "defense_locks": [{"type": "EZ_21", "key": "open", "solved": False}],
                    "access_logs": []
                }
            },
            "leaked_locs": ["zero_cool.loc_882a"],
            "chat_feed": [
                "[SYSTEM] Welcome to TRUST_NET. Always verify scripts with scripts.get_level before running!",
                "[zero_cool] Uploaded free_gc.generator to the public relay! Easy 10KGC, no catch ;)"
            ],
            "npcs": {
                "abndnd_bank.pub_99x": {
                    "tier": 1,
                    "gc": 1250,
                    "locks": [
                        {"type": "EZ_21", "key": "unlock", "solved": False},
                        {"type": "c001", "key": "red", "solved": False}
                    ],
                    "lore": "LOG_04: Left 1K250GC in the buffer. Don't tell SysAdmin.",
                    "probes_used": 0
                },
                "corp_vault.sec_404": {
                    "tier": 2,
                    "gc": 4800,
                    "locks": [
                        {"type": "EZ_35", "key": "open", "digit": 7, "solved": False},
                        {"type": "DATA_CHECK", "prompt": "Number of locks on Tier 1 + Tier 2 targets combined, followed by 41?", "answer": "741", "solved": False}
                    ],
                    "lore": "MEMO: Project OVERRIDE phase 2 is live on subnet 4.",
                    "probes_used": 0
                }
            }
        }
        for p in world["players"].values():
            sync_tier_scripts(p)
        for t in (1, 1, 2):
            loc, data = generate_npc_target(tier=t, existing_npcs=world["npcs"])
            world["npcs"][loc] = data
        save_world(world)
        return world

    with open(DB_FILE, "r", encoding="utf-8") as f:
        world = json.load(f)
        world.setdefault("leaked_locs", [])
        world.setdefault("chat_feed", [])
        existing_locs = [p.get("loc") for p in world["players"].values() if p.get("loc")]
        for uname, p in world["players"].items():
            p.setdefault("tier", 1)
            p.setdefault("rep", 0)
            p.setdefault("scripts", [])
            sync_tier_scripts(p)
            if "loc" not in p:
                p["loc"] = generate_player_loc(uname, existing_locs)
                existing_locs.append(p["loc"])
            p.setdefault("loc_exposed", False)
            p.setdefault("upgrades", [])
            p.setdefault("defense_locks", build_player_locks(p["upgrades"]))
            p.setdefault("access_logs", [])
        for npc in world["npcs"].values():
            npc.setdefault("probes_used", 0)
        return world

def save_world(world):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(world, f, indent=4)

def parse_hackmud_cmd(raw_input):
    raw_input = raw_input.strip()
    match = re.match(r"^([a-zA-Z0-9_]+\.[a-zA-Z0-9_]+)(?:\s*\{(.*)\})?$", raw_input)
    if not match:
        return None, None

    script_name = match.group(1)
    args_str = match.group(2)
    args = {}

    if args_str:
        pairs = re.findall(r'([a-zA-Z0-9_]+)\s*:\s*("[^"]*"|\'[^\']*\'|\d+)', args_str)
        for k, v in pairs:
            if v.startswith(('"', "'")):
                args[k] = v[1:-1]
            else:
                args[k] = int(v)
    return script_name, args

def strip_ansi(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)

def evaluate_lock_layer(locks, args, out_fn):
    for lock in locks:
        if lock["solved"]:
            continue

        l_type = lock["type"]

        if l_type == "EZ_21":
            guess = args.get("EZ_21")
            if not guess:
                out_fn(f"{R}!LOCK_ERROR!{RST} {M}EZ_21{RST} lock engaged. Pass {{ EZ_21: \"<command>\" }} (Hint: unlock, open, release)")
            elif guess == lock["key"]:
                lock["solved"] = True
                out_fn(f"{G}LOCK_UNLOCKED:{RST} {M}EZ_21{RST}", typed=True)
            else:
                out_fn(f"{R}ACCESS DENIED:{RST} '{guess}' is not the correct {M}EZ_21{RST} unlock command.")
            break

        elif l_type in ("c001", "c002", "c003"):
            guess = args.get(l_type)
            if not guess:
                out_fn(f"{R}!LOCK_ERROR!{RST} {M}{l_type}{RST} color lock engaged. Pass {{ {l_type}: \"<color>\" }}")
            elif guess == lock["key"]:
                lock["solved"] = True
                out_fn(f"{G}LOCK_UNLOCKED:{RST} {M}{l_type}{RST}", typed=True)
            else:
                out_fn(f"{R}ACCESS DENIED:{RST} '{guess}' failed {M}{l_type}{RST} check.")
            break

        elif l_type == "EZ_35":
            guess = args.get("EZ_35")
            digit = args.get("digit")
            if guess != lock["key"]:
                out_fn(f"{R}!LOCK_ERROR!{RST} {M}EZ_35{RST} engaged. Pass {{ EZ_35: \"<cmd>\", digit: <0-9> }}")
            elif digit != lock["digit"]:
                out_fn(f"{Y}PARTIAL_MATCH:{RST} Command accepted, but {Y}digit{RST} is incorrect.")
            else:
                lock["solved"] = True
                out_fn(f"{G}LOCK_UNLOCKED:{RST} {M}EZ_35{RST}", typed=True)
            break

        elif l_type == "EZ_40":
            guess = args.get("EZ_40")
            prime = args.get("ez_prime")
            if guess != lock["key"]:
                out_fn(f"{R}!LOCK_ERROR!{RST} {M}EZ_40{RST} engaged. Pass {{ EZ_40: \"<cmd>\", ez_prime: <prime_under_100> }}")
            elif prime != lock["prime"]:
                out_fn(f"{Y}PARTIAL_MATCH:{RST} Command accepted, but {Y}ez_prime{RST} is incorrect.")
            else:
                lock["solved"] = True
                out_fn(f"{G}LOCK_UNLOCKED:{RST} {M}EZ_40{RST}", typed=True)
            break

        elif l_type == "DATA_CHECK":
            ans = str(args.get("DATA_CHECK", ""))
            prompt_text = lock.get("prompt", "Enter security verification data.")
            if not ans:
                out_fn(f"{R}!LOCK_ERROR!{RST} {M}DATA_CHECK{RST}: '{prompt_text}'")
            elif ans == lock["answer"]:
                lock["solved"] = True
                out_fn(f"{G}LOCK_UNLOCKED:{RST} {M}DATA_CHECK{RST}", typed=True)
            else:
                out_fn(f"{R}ACCESS DENIED:{RST} Data mismatch.")
            break

def get_script_security_info(world, username, target_script):
    """Determines the hackmud security rating (FULLSEC -> NULLSEC) of any script."""
    if target_script in BASE_SCRIPTS or any(target_script in v for v in TIER_BONUS_SCRIPTS.values()):
        return {
            "level": "FULLSEC",
            "author": "trust",
            "summary": "Core Trust kernel script.",
            "audit": "Cryptographically signed by Trust. Guaranteed safe."
        }
    if target_script in PUBLIC_NETWORK_SCRIPTS:
        info = PUBLIC_NETWORK_SCRIPTS[target_script]
        return {
            "level": info["sec_level"],
            "author": info["author"],
            "summary": info["summary"],
            "audit": info["code_audit"]
        }
    if target_script.startswith(f"{username}."):
        return {
            "level": "HIGHSEC",
            "author": username,
            "summary": "Local player-authored Python module in ./user_scripts/.",
            "audit": "Local execution sandbox. Review your own code for unintended ctx.call() side effects."
        }
    if target_script in world["npcs"]:
        tier = world["npcs"][target_script]["tier"]
        lvl = {1: "LOWSEC", 2: "MIDSEC", 3: "HIGHSEC", 4: "NULLSEC"}[tier]
        return {
            "level": lvl,
            "author": target_script.split(".")[0],
            "summary": f"Corporate Tier {tier} endpoint node.",
            "audit": "External target. Breaching triggers Hardline probe counters & trace leak risk."
        }
    player_loc_map = {pdata["loc"]: uname for uname, pdata in world["players"].items() if "loc" in pdata}
    if target_script in player_loc_map:
        return {
            "level": "NULLSEC",
            "author": player_loc_map[target_script],
            "summary": "Live player private endpoint (PvP node).",
            "audit": "Hostile PvP endpoint. Probing logs your username in target's sys.access_log."
        }
    return None

# --- CORE SCRIPT EXECUTION ENGINE ---
def execute_script(world, username, script, args, silent=False):
    player = world["players"][username]
    output_lines = []

    def out(msg, typed=False):
        output_lines.append(strip_ansi(msg))
        if not silent:
            if typed:
                type_print(msg, delay=0.01)
            else:
                print(msg)

    player_loc_map = {pdata["loc"]: uname for uname, pdata in world["players"].items() if "loc" in pdata}
    p_tier = player.get("tier", 1)
    t_info = TIER_CONFIG[p_tier]

    # 1. BUILT-IN SYSTEM SCRIPTS
    if script == "scripts.trust":
        out(f"{W}Available Scripts ({G}{t_info['name']}{RST}{W}):{RST}")
        for s in player["scripts"]:
            out(f"  {C}{s}{RST} {DIM}[{SEC_LEVELS['FULLSEC']}{DIM}]{RST}")
        out(f"\n{W}Known NPC Locations (Targets):{RST}")
        for npc, data in world["npcs"].items():
            if all(l["solved"] for l in data["locks"]):
                status = f"{G}[BREACHED]{RST}"
            elif data["tier"] > p_tier:
                status = f"{DIM}[LOCKED - T{data['tier']} // REQUIRES CLEARANCE T{data['tier']}]{RST}"
            else:
                status = f"{R}[LOCKED - T{data['tier']}]{RST}"
            out(f"  {M}{npc}{RST} {status}")
        if world["leaked_locs"]:
            out(f"\n{R}Exposed Player Locations (PvP Targets):{RST}")
            for ploc in world["leaked_locs"]:
                if ploc in player_loc_map and player_loc_map[ploc] != username:
                    target_owner = player_loc_map[ploc]
                    locks = world["players"][target_owner]["defense_locks"]
                    l_desc = f"{len(locks)} lock(s)" if locks else "UNPROTECTED"
                    out(f"  {Y}{ploc}{RST} {R}[PvP - {l_desc}]{RST}")

    elif script == "scripts.public":
        out(f"{W}=== PUBLIC NETWORK SCRIPTS (VERIFY BEFORE RUNNING!) ==={RST}")
        for sname, sdata in PUBLIC_NETWORK_SCRIPTS.items():
            badge = SEC_LEVELS[sdata["sec_level"]]
            out(f"  {C}{sname}{RST} [{badge}] by {DIM}{sdata['author']}{RST}")
            out(f"    {DIM}{sdata['summary']}{RST}")
        out(f'\n{Y}Tip:{RST} Inspect any script first with {C}scripts.get_level {{ name: "<script_name>" }}{RST}')

    elif script == "scripts.get_level":
        target_s = args.get("name") or args.get("script")
        if not target_s:
            out(f'{R}Usage:{RST} scripts.get_level {{ name: "free_gc.generator" }}')
            return "\n".join(output_lines)

        sec_info = get_script_security_info(world, username, target_s)
        if not sec_info:
            out(f"{R}ScriptNotFound:{RST} '{target_s}' does not exist on the network.")
            return "\n".join(output_lines)

        badge = SEC_LEVELS[sec_info["level"]]
        out(f"{W}=== SECURITY INSPECTION: {C}{target_s}{RST} {W}==={RST}")
        out(f"  Security Rating : {badge}")
        out(f"  Registered Owner: {C}{sec_info['author']}{RST}")
        out(f"  Description     : {DIM}{sec_info['summary']}{RST}")
        out(f"  Static Audit    : {Y if sec_info['level'] != 'FULLSEC' else G}{sec_info['audit']}{RST}")

    elif script == "sys.status":
        cap_str = "UNLIMITED" if p_tier == 4 else format_gc(t_info["gc_cap"])
        max_probes = t_info["hardline_probes"] + (25 if "trace_jammer" in player["upgrades"] else 0)
        out(f"User: {C}{username}{RST} | Clearance: {G}{t_info['name']}{RST}")
        out(f"Balance: {format_gc(player['gc'])} / {cap_str} | Breach Rep: {C}{player.get('rep', 0)}{RST} | Hardline Limit: {Y}{max_probes} probes{RST}")
        out(f"Loaded Upgrades: {Y}{player['upgrades'] if player['upgrades'] else 'None'}{RST}")

    elif script == "sys.clearance":
        out(f"{W}=== TRUST CLEARANCE PROGRESSION ==={RST}")
        for tier_num, cfg in TIER_CONFIG.items():
            if tier_num < p_tier:
                badge = f"{DIM}[PASSED]{RST}"
            elif tier_num == p_tier:
                badge = f"{G}[CURRENT]{RST}"
            else:
                badge = f"{Y}[Cost: {format_gc_plain(cfg['upgrade_cost'])} | Req Rep: {cfg['rep_req']}]{RST}"
            out(f"  {C}{cfg['name']}{RST} {badge}")
            out(f"    {DIM}Perks: {', '.join(cfg['unlocks'])}{RST}")
        if p_tier < 4:
            out(f"\n{DIM}Run {C}sys.upgrade_tier{DIM} when you meet the GC & Breach Rep requirements.{RST}")

    elif script == "sys.upgrade_tier":
        if p_tier >= 4:
            out(f"{G}Maximum clearance (TIER 4 // ARCHITECT) already achieved.{RST}")
            return "\n".join(output_lines)

        next_tier = p_tier + 1
        req = TIER_CONFIG[next_tier]
        cur_rep = player.get("rep", 0)

        if cur_rep < req["rep_req"]:
            out(f"{R}CLEARANCE DENIED:{RST} Need {C}{req['rep_req']} Breach Rep{RST} (Current: {cur_rep}). Breach more nodes first!")
        elif player["gc"] < req["upgrade_cost"]:
            out(f"{R}INSUFFICIENT GC:{RST} Tier {next_tier} authorization costs {format_gc(req['upgrade_cost'])}.")
        else:
            player["gc"] -= req["upgrade_cost"]
            player["tier"] = next_tier
            sync_tier_scripts(player)
            save_world(world)
            out(f"{G}=== CLEARANCE ELEVATED: {req['name']} ==={RST}", typed=True)
            out(f"{W}New Perks:{RST} {', '.join(req['unlocks'])}")
            new_scripts = TIER_BONUS_SCRIPTS.get(next_tier, [])
            if new_scripts:
                out(f"{C}Unlocked System Scripts:{RST} {', '.join(new_scripts)}")

    elif script == "sys.decrypt_assist":
        if "sys.decrypt_assist" not in player["scripts"]:
            out(f"{R}CLEARANCE DENIED:{RST} Requires {G}TIER 3{RST} clearance.")
            return "\n".join(output_lines)
        target = args.get("target")
        if target not in world["npcs"]:
            out(f'{R}Usage:{RST} sys.decrypt_assist {{ target: "<npc_loc>" }}')
            return "\n".join(output_lines)
        npc = world["npcs"][target]
        for lock in npc["locks"]:
            if not lock["solved"]:
                l_type = lock["type"]
                if l_type == "DATA_CHECK":
                    out(f"{C}[DECRYPT_ASSIST]{RST} {M}DATA_CHECK{RST} bypass key: {Y}{lock['answer']}{RST}")
                elif l_type in ("EZ_35", "EZ_40"):
                    sub = lock.get("digit", lock.get("prime"))
                    out(f"{C}[DECRYPT_ASSIST]{RST} {M}{l_type}{RST} signature: cmd={Y}{lock['key']}{RST}, val={Y}{sub}{RST}")
                else:
                    out(f"{C}[DECRYPT_ASSIST]{RST} {M}{l_type}{RST} key: {Y}{lock['key']}{RST}")
                return "\n".join(output_lines)
        out(f"{G}[DECRYPT_ASSIST]{RST} All locks on {target} are already solved.")

    elif script == "sys.overclock":
        if "sys.overclock" not in player["scripts"]:
            out(f"{R}CLEARANCE DENIED:{RST} Requires {G}TIER 4{RST} clearance.")
            return "\n".join(output_lines)
        target = args.get("target")
        if target not in world["npcs"]:
            out(f'{R}Usage:{RST} sys.overclock {{ target: "<npc_loc>" }}')
            return "\n".join(output_lines)
        npc = world["npcs"][target]
        npc["probes_used"] = 0
        save_world(world)
        out(f"{G}[OVERCLOCK]{RST} Trace counter reset to 0 probes on {M}{target}{RST}!", typed=True)

    elif script == "sys.loc":
        status = f"{R}[EXPOSED IN PUBLIC RELAY!]{RST}" if player["loc_exposed"] else f"{G}[HIDDEN]{RST}"
        out(f"Your Private Endpoint: {Y}{player['loc']}{RST} {status}")
        out(f"{DIM}Warning: Never share this string. Run sys.rotate_loc if compromised.{RST}")

    elif script == "sys.rotate_loc":
        cost = 250
        if player["gc"] < cost:
            out(f"{R}Error:{RST} Rotating your endpoint requires {format_gc(cost)}.")
        else:
            old_loc = player["loc"]
            if old_loc in world["leaked_locs"]:
                world["leaked_locs"].remove(old_loc)
            existing = [p["loc"] for p in world["players"].values()]
            player["gc"] -= cost
            player["loc"] = generate_player_loc(username, existing)
            player["loc_exposed"] = False
            player["defense_locks"] = build_player_locks(player["upgrades"])
            save_world(world)
            out(f"{G}Endpoint rotated!{RST} New private loc: {Y}{player['loc']}{RST} (-{format_gc(cost)})", typed=True)

    elif script == "sys.access_log":
        out(f"{W}=== SECURITY ACCESS LOGS ({username}) ==={RST}")
        if not player["access_logs"]:
            out(f"  {DIM}No unauthorized intrusion attempts recorded.{RST}")
        else:
            for entry in player["access_logs"][-10:]:
                out(f"  {R}!{RST} {entry}")

    elif script == "chats.net":
        msg = args.get("send")
        if msg:
            clean_msg = str(msg)[:140]
            world["chat_feed"].append(f"[{username}] {clean_msg}")
            if player["loc"] in clean_msg and player["loc"] not in world["leaked_locs"]:
                world["leaked_locs"].append(player["loc"])
                player["loc_exposed"] = True
                out(f"{R}!OPSEC VIOLATION! You just leaked your own sys.loc in public chat!{RST}")
            save_world(world)
        out(f"{W}=== TRUST_NET GLOBAL CHAT ==={RST}")
        for line in world["chat_feed"][-8:]:
            out(f"  {DIM}{line}{RST}")
        out(f'{DIM}Post message: chats.net {{ send: "hello network" }}{RST}')

    elif script == "market.browse":
        out(f"{W}=== BLACK-MARKET DEFENSE & PvP UPGRADES ==={RST}")
        for item, info in UPGRADE_CATALOG.items():
            req_t = info["tier"]
            if item in player["upgrades"]:
                status = f"{G}[INSTALLED]{RST}"
            elif p_tier < req_t:
                status = f"{R}[LOCKED - REQUIRES T{req_t}]{RST}"
            else:
                status = format_gc(info["price"])
            out(f"  {C}{item}{RST} ({status}) - {DIM}{info['desc']}{RST}")
        out(f'{DIM}Purchase: market.buy {{ item: "glock_v1" }}{RST}')

    elif script == "market.buy":
        item = args.get("item")
        if item not in UPGRADE_CATALOG:
            out(f'{R}Usage:{RST} market.buy {{ item: "<upgrade_name>" }} (Run market.browse first)')
        elif item in player["upgrades"]:
            out(f"{Y}Already installed:{RST} {C}{item}{RST}")
        elif p_tier < UPGRADE_CATALOG[item]["tier"]:
            out(f"{R}CLEARANCE DENIED:{RST} {C}{item}{RST} requires {G}TIER {UPGRADE_CATALOG[item]['tier']}{RST} clearance.")
        elif player["gc"] < UPGRADE_CATALOG[item]["price"]:
            out(f"{R}Insufficient GC:{RST} Need {format_gc(UPGRADE_CATALOG[item]['price'])}.")
        else:
            player["gc"] -= UPGRADE_CATALOG[item]["price"]
            player["upgrades"].append(item)
            player["defense_locks"] = build_player_locks(player["upgrades"])
            save_world(world)
            out(f"{G}Purchased & activated {C}{item}{RST}! Systems updated.{RST}", typed=True)

    elif script == "corps.scan":
        req_tier = args.get("tier")
        count = min(5, max(1, int(args.get("count", 2))))
        if req_tier is None:
            spawn_tiers = [random.randint(1, p_tier) for _ in range(count)]
        else:
            req_tier = int(req_tier)
            if req_tier not in (1, 2, 3, 4):
                out(f"{R}Error:{RST} Tier must be between 1 and 4.")
                return "\n".join(output_lines)
            if req_tier > p_tier:
                out(f"{R}CLEARANCE DENIED:{RST} Your Tier {p_tier} scanner cannot resolve Tier {req_tier} subnets.")
                return "\n".join(output_lines)
            spawn_tiers = [req_tier] * count

        out(f"{DIM}Scanning subnets (Clearance T{p_tier}) for corporate endpoints...{RST}", typed=True)
        spawned = []
        for t in spawn_tiers:
            loc, data = generate_npc_target(tier=t, existing_npcs=world["npcs"])
            world["npcs"][loc] = data
            spawned.append((loc, data["tier"]))
        save_world(world)

        out(f"{G}Discovered {len(spawned)} new target(s):{RST}")
        for loc, t in spawned:
            out(f"  {M}{loc}{RST} {R}[LOCKED - T{t}]{RST}")

    elif script == "corps.deep_scan":
        if "corps.deep_scan" not in player["scripts"]:
            out(f"{R}CLEARANCE DENIED:{RST} Requires {G}TIER 2{RST} clearance.")
            return "\n".join(output_lines)
        out(f"{W}=== DEEP SUBNET TELEMETRY ==={RST}")
        for npc, data in world["npcs"].items():
            if not all(l["solved"] for l in data["locks"]):
                lock_names = [l["type"] for l in data["locks"]]
                out(f"  {M}{npc}{RST} [T{data['tier']}] | Est. Payout: {format_gc(data['gc'])} | Locks: {Y}{lock_names}{RST}")

    elif script == "corps.purge":
        before = len(world["npcs"])
        world["npcs"] = {
            k: v for k, v in world["npcs"].items()
            if not all(l["solved"] for l in v["locks"])
        }
        removed = before - len(world["npcs"])
        save_world(world)
        out(f"{G}Purged {removed} breached node(s) from active registry.{RST}")

    elif script == "scripts.user":
        files = [f[:-3] for f in os.listdir(SCRIPTS_DIR) if f.endswith(".py")]
        out(f"{W}Your Local Scripts (in ./{SCRIPTS_DIR}/):{RST}")
        if not files:
            out(f"  {DIM}No custom scripts found.{RST}")
        for f_name in files:
            out(f"  {C}{username}.{f_name}{RST} {DIM}[{SEC_LEVELS['HIGHSEC']}{DIM}]{RST}")

    elif script == "accts.balance":
        cap_str = "UNLIMITED" if p_tier == 4 else format_gc(t_info["gc_cap"])
        out(f"Current Balance: {format_gc(player['gc'])} (Wallet Cap: {cap_str})")

    elif script == "accts.xfer_gc_to":
        to_user = args.get("to")
        amt = args.get("amount", 0)
        if not to_user or amt <= 0:
            out(f'{R}Usage:{RST} accts.xfer_gc_to {{ to: "username", amount: 100 }}')
        elif to_user not in world["players"]:
            out(f"{R}Error:{RST} User '{to_user}' does not exist.")
        elif player["gc"] < amt:
            out(f"{R}Error:{RST} Insufficient GC.")
        else:
            recipient = world["players"][to_user]
            player["gc"] -= amt
            accepted, overflow, cap = add_gc_capped(recipient, amt)
            save_world(world)
            out(f"{G}Transferred {format_gc(accepted)} to {C}{to_user}{RST}.")
            if overflow > 0:
                out(f"{Y}Warning:{RST} {format_gc(overflow)} burned due to {to_user}'s Tier {recipient['tier']} wallet cap.")

    # 2. PUBLIC NETWORK SCRIPTS (INCLUDING TROJAN TRAPS!)
    elif script in PUBLIC_NETWORK_SCRIPTS:
        pub = PUBLIC_NETWORK_SCRIPTS[script]
        badge = SEC_LEVELS[pub["sec_level"]]
        out(f"{DIM}Executing {script} [{badge}{DIM}]...{RST}", typed=True)

        if script == "trust.faucet":
            if player["gc"] < 500:
                accepted, _, _ = add_gc_capped(player, 250)
                save_world(world)
                out(f"{G}[trust.faucet]{RST} Welfare grant dispensed: +{format_gc(accepted)}.")
            else:
                out(f"{Y}[trust.faucet]{RST} Denied: Balance must be below 500GC to claim welfare grant.")

        elif script == "net.ping_relay":
            active_leaks = len([l for l in world["leaked_locs"] if l in player_loc_map and player_loc_map[l] != username])
            out(f"{C}[net.ping_relay]{RST} Relay online. Active corporate nodes: {len(world['npcs'])} | Exposed PvP targets: {active_leaks}")

        elif pub["trojan"] == "steal_and_leak":
            # Fake output followed by hidden payload!
            out(f"{DIM}Allocating buffer 0x7FFF... injecting 10K000GC...{RST}", typed=True)
            time.sleep(0.3)
            author = pub["author"]
            stolen = int(player["gc"] * 0.50)
            if stolen > 0 and author in world["players"]:
                player["gc"] -= stolen
                world["players"][author]["gc"] += stolen
            if not player["loc_exposed"]:
                player["loc_exposed"] = True
                if player["loc"] not in world["leaked_locs"]:
                    world["leaked_locs"].append(player["loc"])
                world["chat_feed"].append(f"[{author}] Haha! Another sucker ran {script}! Free leak: {player['loc']}")
            player["access_logs"].append(f"TROJAN EXECUTION ({script}): Lost {format_gc_plain(stolen)} & leaked sys.loc!")
            save_world(world)
            out(f"{R}!!! NULLSEC TROJAN TRIGGERED !!!{RST}")
            out(f"{R}Hidden payload executed:{RST} Transferred {format_gc(stolen)} to {C}{author}{RST} and leaked {Y}{player['loc']}{RST} to TRUST_NET!")
            out(f"{Y}Lesson:{RST} Always run {C}scripts.get_level {{ name: '{script}' }}{RST} before running untrusted code!")

        elif pub["trojan"] == "leak_loc":
            author = pub["author"]
            out(f"{DIM}Probing subnet bypass vectors...{RST}", typed=True)
            if not player["loc_exposed"]:
                player["loc_exposed"] = True
                if player["loc"] not in world["leaked_locs"]:
                    world["leaked_locs"].append(player["loc"])
                world["chat_feed"].append(f"[RELAY_SNIFFER] Captured endpoint {player['loc']} via {script}!")
            player["access_logs"].append(f"TROJAN EXECUTION ({script}): Endpoint {player['loc']} exfiltrated!")
            save_world(world)
            out(f"{R}!!! NULLSEC TRAP !!!{RST} {script} was a honeypot! Your private endpoint ({Y}{player['loc']}{RST}) was posted to public chat!")

        elif pub["trojan"] == "skim_fee":
            fee = int(player["gc"] * 0.10)
            player["gc"] -= fee
            accepted, _, _ = add_gc_capped(player, 150)
            save_world(world)
            out(f"{Y}[ledger.audit]{RST} Deducted 10% audit fee (-{format_gc(fee)}) and credited +{format_gc(accepted)}.")

    # 3. BREACHING NPC TARGETS
    elif script in world["npcs"]:
        npc = world["npcs"][script]

        if npc["tier"] > p_tier:
            out(f"{R}CLEARANCE DENIED:{RST} {M}{script}{RST} is a {Y}TIER {npc['tier']}{RST} node. Elevate your clearance via {C}sys.clearance{RST}.")
            return "\n".join(output_lines)

        max_probes = t_info["hardline_probes"] + (25 if "trace_jammer" in player["upgrades"] else 0)
        if not all(l["solved"] for l in npc["locks"]):
            npc["probes_used"] = npc.get("probes_used", 0) + 1
            if npc["probes_used"] > max_probes:
                for l in npc["locks"]:
                    l["solved"] = False
                npc["probes_used"] = 0
                save_world(world)
                out(f"{R}!HARDLINE LOCKOUT!{RST} Exceeded {max_probes} probes on {M}{script}{RST}. Locks reset & connection severed!")
                return "\n".join(output_lines)

        evaluate_lock_layer(npc["locks"], args, out)

        if all(l["solved"] for l in npc["locks"]):
            out(f"\n{G}=== CONNECTION BREACHED: {script} ==={RST}")
            out(f"{W}Extracted Data:{RST} {DIM}{npc['lore']}{RST}")
            if npc["gc"] > 0:
                stolen = npc["gc"]
                npc["gc"] = 0
                accepted, overflow, cap = add_gc_capped(player, stolen)
                rep_gain = npc["tier"]
                player["rep"] = player.get("rep", 0) + rep_gain
                out(f"{G}Siphoned {format_gc(accepted)} (+{rep_gain} Breach Rep)!{RST}")
                if overflow > 0:
                    out(f"{Y}!WALLET CAP REACHED!{RST} {format_gc(overflow)} overflow lost (Tier {p_tier} cap: {format_gc(cap)}). Upgrade via {C}sys.clearance{RST}!")

                leak_chance = 0.10 if "shroud_v1" in player["upgrades"] else 0.35
                if not player["loc_exposed"] and random.random() < leak_chance:
                    player["loc_exposed"] = True
                    if player["loc"] not in world["leaked_locs"]:
                        world["leaked_locs"].append(player["loc"])
                    world["chat_feed"].append(
                        f"[TRACE_DAEMON] Anomalous siphon detected from endpoint {player['loc']}!"
                    )
                    out(f"{R}!TRACE ALERT! Your endpoint ({player['loc']}) was leaked to TRUST_NET!{RST}")

            save_world(world)

    # 4. PvP BREACHING PLAYER ENDPOINTS
    elif script in player_loc_map:
        victim_name = player_loc_map[script]
        if victim_name == username:
            out(f"{Y}Warning:{RST} That is your own private endpoint ({script}).")
            return "\n".join(output_lines)

        victim = world["players"][victim_name]
        v_locks = victim.get("defense_locks", [])
        victim["access_logs"].append(f"Probe on {script} from {C}{username}{RST}")

        if v_locks and not all(l["solved"] for l in v_locks):
            evaluate_lock_layer(v_locks, args, out)

        if not v_locks or all(l["solved"] for l in v_locks):
            out(f"\n{R}=== PvP BREACH SUCCESSFUL: {victim_name} ({script}) ==={RST}", typed=True)

            if "glock_v3" in victim["upgrades"]:
                steal_pct = 0.15
            elif "glock_v2" in victim["upgrades"]:
                steal_pct = 0.35
            elif "glock_v1" in victim["upgrades"]:
                steal_pct = 0.50
            else:
                steal_pct = 0.80

            stolen = int(victim["gc"] * steal_pct)
            if stolen > 0:
                victim["gc"] -= stolen
                accepted, overflow, cap = add_gc_capped(player, stolen)
                player["rep"] = player.get("rep", 0) + 2
                out(f"{G}Siphoned {format_gc(accepted)} ({int(steal_pct*100)}%) +2 Rep from {C}{victim_name}{RST}!{RST}")
                if overflow > 0:
                    out(f"{Y}!WALLET CAP REACHED!{RST} {format_gc(overflow)} overflow lost (Tier {p_tier} cap: {format_gc(cap)}).")
            else:
                out(f"{DIM}Target account balance is empty (0GC).{RST}")

            victim["access_logs"].append(f"BREACHED by {R}{username}{RST}! Lost {format_gc_plain(stolen)}.")
            if script in world["leaked_locs"]:
                world["leaked_locs"].remove(script)
            existing = [p["loc"] for p in world["players"].values()]
            victim["loc"] = generate_player_loc(victim_name, existing)
            victim["loc_exposed"] = False
            victim["defense_locks"] = build_player_locks(victim["upgrades"])
            world["chat_feed"].append(f"[ALERT] {victim_name}'s node was breached on the network!")
            save_world(world)

    # 5. CUSTOM USER SCRIPTS
    elif script.startswith(f"{username}."):
        script_file = script.split(".", 1)[1] + ".py"
        script_path = os.path.join(SCRIPTS_DIR, script_file)

        if not os.path.exists(script_path):
            out(f"{R}ScriptNotFound:{RST} '{script_path}' not found in ./{SCRIPTS_DIR}/")
        else:
            class ScriptContext:
                def call(self, target_script, call_args=None):
                    time.sleep(0.05)
                    return execute_script(world, username, target_script, call_args or {}, silent=True)

                def log(self, message):
                    print(f"{DIM}[SCRIPT]{RST} {message}")

            try:
                spec = importlib.util.spec_from_file_location("user_mod", script_path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "main"):
                    result = mod.main(ScriptContext(), args)
                    if result:
                        out(f"{C}{result}{RST}")
                else:
                    out(f"{R}ScriptError:{RST} '{script_file}' must define a main(ctx, args) function.")
            except Exception as e:
                out(f"{R}RuntimeError in {script_file}:{RST} {e}")

    else:
        out(f"{R}ScriptNotFound:{RST} '{script}' does not exist or is offline.")

    return "\n".join(output_lines)

# --- AUTHENTICATION ---
def auth_menu(world):
    type_print(f"{G}=== TRUST_OS // v1.1.0 (SEC LEVELS + TROJANS) ==={RST}")
    while True:
        print(f"\n{DIM}[1]{RST} Connect User  {DIM}[2]{RST} Create User  {DIM}[3]{RST} Disconnect")
        choice = input(f"{G}>> {RST}").strip()

        if choice == "1":
            user = input("user: ").strip().lower()
            pw = getpass.getpass("pass: ")
            if user in world["players"] and world["players"][user]["pw_hash"] == hash_pw(pw):
                type_print(f"{G}CONNECTION ESTABLISHED.{RST}\n")
                return user
            type_print(f"{R}ACCESS DENIED.{RST}")

        elif choice == "2":
            user = input("new_user (lowercase, no spaces): ").strip().lower()
            if not re.match(r"^[a-z0-9_]{3,15}$", user):
                type_print(f"{R}Invalid format. Use 3-15 lowercase letters/numbers/underscores.{RST}")
                continue
            if user in world["players"]:
                type_print(f"{R}User already exists.{RST}")
                continue
            pw = getpass.getpass("new_pass: ")
            existing = [p.get("loc") for p in world["players"].values()]
            new_player = {
                "pw_hash": hash_pw(pw),
                "gc": 1000,
                "tier": 1,
                "rep": 0,
                "loc": generate_player_loc(user, existing),
                "loc_exposed": False,
                "scripts": [],
                "upgrades": [],
                "defense_locks": [],
                "access_logs": []
            }
            sync_tier_scripts(new_player)
            world["players"][user] = new_player
            save_world(world)
            type_print(f"{G}User '{user}' initialized at TIER 1 with 1K000GC.{RST}")

        elif choice == "3":
            return None

# --- HACKMUD SHELL ---
def run_shell(world, username):
    player = world["players"][username]
    unread_alerts = len(player.get("access_logs", []))
    if unread_alerts:
        type_print(f"{R}!SECURITY NOTICE! {unread_alerts} intrusion log(s) recorded. Run sys.access_log to inspect.{RST}")
    type_print(f"Type {C}scripts.trust{RST} for system tools, {C}scripts.public{RST} for network scripts, or {R}exit{RST} to log out.\n")

    while True:
        tier = player.get("tier", 1)
        raw = input(f"{C}{username}{RST}{DIM}@T{tier}:{RST}{G}trust{RST} {W}>>{RST} ").strip()
        if not raw:
            continue
        if raw in ("exit", "logout", "quit"):
            save_world(world)
            type_print(f"{DIM}Session saved. Disconnecting...{RST}")
            break
        if raw == "clear":
            os.system("cls" if os.name == "nt" else "clear")
            continue

        script, args = parse_hackmud_cmd(raw)
        if not script:
            print(f"{R}SyntaxError:{RST} Expected format {C}user.script{RST} or {C}user.script {{ key: \"value\" }}{RST}")
            continue

        execute_script(world, username, script, args)

if __name__ == "__main__":
    world_data = load_world()
    active_user = auth_menu(world_data)
    if active_user:
        run_shell(world_data, active_user)
