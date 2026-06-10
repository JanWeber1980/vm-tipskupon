"""
VM 2026 Tipskupon — Streamlit app
"""
import json
import os
import hashlib
from datetime import datetime, timezone
import streamlit as st

# ── Paths ────────────────────────────────────────────────────────────────────
BASE = os.path.dirname(__file__)
MATCHES_FILE = os.path.join(BASE, "data", "matches.json")
USERS_FILE   = os.path.join(BASE, "data", "users.json")
SPECIAL_FILE = os.path.join(BASE, "data", "special_results.json")
ADMIN_PW     = os.environ.get("ADMIN_PW", "vm2026admin")

ALL_TEAMS = sorted([
    "Mexico","South Africa","Korea Republic","Czechia",
    "Canada","Bosnia and Herzegovina","Qatar","Switzerland",
    "Brazil","Morocco","Haiti","Scotland",
    "USA","Paraguay","Australia","Türkiye",
    "Germany","Curaçao","Côte d'Ivoire","Ecuador",
    "Netherlands","Japan","Sweden","Tunisia",
    "Belgium","Egypt","IR Iran","New Zealand",
    "Spain","Cabo Verde","Saudi Arabia","Uruguay",
    "France","Senegal","Iraq","Norway",
    "Argentina","Algeria","Austria","Jordan",
    "Portugal","Congo DR","Uzbekistan","Colombia",
    "England","Croatia","Ghana","Panama",
])

SPECIAL_PTS = {"winner": 10, "second": 6, "third": 4, "fourth": 3, "top_scorer": 8}

# ── Auth helpers ──────────────────────────────────────────────────────────────
def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

# ── Data I/O ──────────────────────────────────────────────────────────────────
def load_matches():
    with open(MATCHES_FILE) as f:
        return json.load(f)

def save_matches(matches):
    with open(MATCHES_FILE, "w") as f:
        json.dump(matches, f, indent=2, ensure_ascii=False)

def load_users():
    try:
        with open(USERS_FILE) as f:
            return json.load(f)
    except Exception:
        return {}

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)

def load_special():
    try:
        with open(SPECIAL_FILE) as f:
            return json.load(f)
    except Exception:
        return {"winner": None, "second": None, "third": None, "fourth": None, "top_scorer": None}

def save_special(data):
    with open(SPECIAL_FILE, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ── Scoring ───────────────────────────────────────────────────────────────────
def match_result(m):
    if m["home_score"] is None or m["away_score"] is None:
        return None
    if m["home_score"] > m["away_score"]:   return "1"
    elif m["home_score"] == m["away_score"]: return "x"
    else:                                    return "2"

def calc_points(user_data, matches, special_results):
    preds = user_data.get("predictions", {})
    pts = 0.0
    correct = 0
    total_decided = 0
    best_win = 0.0
    cur_streak = 0
    best_streak = 0
    all_odds = []

    finished = sorted([m for m in matches if match_result(m) is not None], key=lambda m: m["date"])
    for m in finished:
        res = match_result(m)
        pick = preds.get(m["id"])
        total_decided += 1
        if pick is not None:
            o = m.get(f"odds_{pick}", 1.0)
            all_odds.append(o)
            if pick.lower() == res.lower():
                pts += o
                correct += 1
                best_win = max(best_win, round(o, 2))
                cur_streak += 1
                best_streak = max(best_streak, cur_streak)
            else:
                cur_streak = 0
        else:
            cur_streak = 0

    sp = user_data.get("special", {})
    special_pts = 0.0
    for key, val in SPECIAL_PTS.items():
        if special_results.get(key) and sp.get(key, "").strip().lower() == special_results[key].strip().lower():
            special_pts += val

    return {
        "pts":           round(pts + special_pts, 2),
        "match_pts":     round(pts, 2),
        "special_pts":   round(special_pts, 2),
        "correct":       correct,
        "total_decided": total_decided,
        "win_rate":      round(correct / total_decided * 100, 1) if total_decided else 0.0,
        "streak":        cur_streak,
        "best_streak":   best_streak,
        "best_win":      round(best_win, 2),
        "avg_odds":      round(sum(all_odds) / len(all_odds), 2) if all_odds else 0.0,
        "n_picked":      len([m for m in matches if m["id"] in preds]),
        "avg_odds_all":  round(sum(m.get(f"odds_{preds[m['id']]}", 1.0) for m in matches if m["id"] in preds) / len([m for m in matches if m["id"] in preds]), 2) if any(m["id"] in preds for m in matches) else 0.0,
    }

def leaderboard(users, matches, special_results):
    rows = []
    for name, udata in users.items():
        s = calc_points(udata, matches, special_results)
        rows.append({"name": name, **s})
    rows.sort(key=lambda r: (-r["pts"], -r["correct"]))
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    return rows

# ── Streamlit config ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="VM 2026 Tipskupon",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@400;600;700;800;900&family=Barlow:wght@400;500;600&display=swap');

* { box-sizing: border-box; }
html, body, [class*="css"] {
    font-family: 'Barlow', sans-serif !important;
    background-color: #060C18 !important;
    color: #E8EAF0 !important;
}
.stApp { background: #060C18 !important; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 1rem 2rem 2rem !important; max-width: 1200px !important; }

/* Hero */
.vm-hero {
    background: linear-gradient(135deg, #0A1628 0%, #0D1F42 50%, #0A1628 100%);
    border: 1px solid #1E3A6E;
    border-radius: 16px;
    padding: 20px 28px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
}
.vm-hero-title {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 2.2rem;
    font-weight: 900;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    background: linear-gradient(90deg, #F5A623, #FFD060);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    line-height: 1;
}
.vm-hero-sub {
    font-size: 0.9rem;
    color: #B0BED8;
    font-weight: 500;
    margin-top: 4px;
}
.vm-hero-user {
    font-size: 1rem;
    color: #F5A623;
    font-weight: 700;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: #0D1526 !important;
    border-radius: 10px !important;
    padding: 4px !important;
    gap: 4px !important;
    border: 1px solid #1E3A6E !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border-radius: 8px !important;
    color: #9AACC8 !important;
    font-family: 'Barlow Condensed', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
    padding: 8px 16px !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #1A3A8A, #1E4FC4) !important;
    color: #FFFFFF !important;
}

/* Cards */
.match-card {
    background: #0D1526;
    border: 1px solid #1A2D4E;
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 8px;
}
.match-card.picked-1 { border-left: 4px solid #4A9EFF; }
.match-card.picked-x { border-left: 4px solid #C084FC; }
.match-card.picked-2 { border-left: 4px solid #FF6B6B; }
.match-card.correct  { border-left: 4px solid #00D084 !important; background: #071A0F !important; }
.match-card.wrong    { border-left: 4px solid #FF4757 !important; background: #190707 !important; }

.match-teams {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.1rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: #FFFFFF;
}
.match-meta {
    font-size: 0.73rem;
    color: #8A9AB8;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.07em;
}
.match-score {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.5rem;
    font-weight: 800;
    color: #F5A623;
}
.group-header {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.3rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #F5A623;
    padding: 12px 0 6px;
    border-bottom: 2px solid #1A3A6E;
    margin-bottom: 12px;
    margin-top: 8px;
}

/* Leaderboard */
.lb-row {
    display: flex;
    align-items: center;
    background: #0D1526;
    border: 1px solid #1E3050;
    border-radius: 12px;
    padding: 14px 20px;
    margin-bottom: 8px;
    gap: 16px;
}
.lb-row.top1 { background: #14100A; border-color: #F5A623; }
.lb-row.top2 { background: #0E0E14; border-color: #C0C0C0; }
.lb-row.top3 { background: #100C08; border-color: #CD7F32; }
.lb-row.me   { border-color: #4A9EFF !important; }
.lb-rank {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.8rem;
    font-weight: 900;
    min-width: 48px;
    text-align: center;
    color: #FFFFFF;
}
.lb-name {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.25rem;
    font-weight: 700;
    text-transform: uppercase;
    flex: 1;
    color: #FFFFFF;
}
.lb-pts {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.8rem;
    font-weight: 900;
    color: #F5A623;
    min-width: 80px;
    text-align: right;
}
.lb-stat {
    font-size: 0.78rem;
    color: #8A9AB8;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    text-align: center;
    min-width: 64px;
}
.lb-stat b { display: block; color: #D0DCEE; font-size: 0.95rem; font-weight: 700; }

/* Stat cards */
.stat-card {
    background: #0D1526;
    border: 1px solid #1A2D4E;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}
.stat-val {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 2.2rem;
    font-weight: 900;
    color: #F5A623;
    line-height: 1;
}
.stat-lbl {
    font-size: 0.72rem;
    color: #8A9AB8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-top: 4px;
}

/* Awards */
.award-card {
    background: #0D1526;
    border: 1px solid #1A2D4E;
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    gap: 14px;
}
.award-icon { font-size: 1.8rem; min-width: 44px; text-align: center; }
.award-title {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    color: #F5A623;
    letter-spacing: 0.05em;
}
.award-name { font-size: 1.05rem; color: #FFFFFF; font-weight: 600; }
.award-sub  { font-size: 0.78rem; color: #8A9AB8; }

/* Pick badges for all-tips table */
.pick-badge {
    display: inline-block;
    border-radius: 5px;
    padding: 3px 9px;
    font-family: 'Barlow Condensed', sans-serif !important;
    font-weight: 700;
    font-size: 0.9rem;
    text-align: center;
    min-width: 32px;
}
.pick-1        { background: #0D2550; color: #6ABAFF; border: 1px solid #2A5EA0; }
.pick-x        { background: #1A0D30; color: #C084FC; border: 1px solid #6B3FA0; }
.pick-2        { background: #2A0D0D; color: #FF8080; border: 1px solid #A03030; }
.pick-correct  { background: #071A0F; color: #00D084; border: 1px solid #00885A; }
.pick-wrong    { background: #190707; color: #FF6060; border: 1px solid #882020; }
.pick-none     { background: #0D1020; color: #3A4A60; border: 1px solid #1A2030; }

/* All-tips table */
.tips-table { width: 100%; border-collapse: collapse; }
.tips-table th {
    background: #0A1428;
    color: #B0C4DE;
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 8px 12px;
    border-bottom: 2px solid #1A3A6E;
    white-space: nowrap;
}
.tips-table td {
    padding: 6px 10px;
    border-bottom: 1px solid #0F1C30;
    vertical-align: middle;
}
.tips-table tr:hover td { background: #0D1830; }
.tips-match-name {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-weight: 700;
    font-size: 0.95rem;
    color: #FFFFFF;
    white-space: nowrap;
}
.tips-match-meta { font-size: 0.72rem; color: #8A9AB8; }

/* Login */
.login-card {
    background: #0D1526;
    border: 1px solid #1E3A6E;
    border-radius: 16px;
    padding: 32px 36px;
    max-width: 440px;
    margin: 0 auto;
}
.login-card-title {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 1.6rem;
    font-weight: 900;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #F5A623;
    text-align: center;
    margin-bottom: 6px;
}
.login-card-sub { font-size: 0.85rem; color: #8A9AB8; text-align: center; margin-bottom: 20px; }

div[data-testid="stMetric"] {
    background: #0D1526 !important;
    border: 1px solid #1A2D4E !important;
    border-radius: 12px !important;
    padding: 14px 18px !important;
}
div[data-testid="stMetric"] label { color: #8A9AB8 !important; }
hr { border-color: #1A2D4E !important; }

/* Progress bar */
.prog-wrap {
    background: #0D1526;
    border: 1px solid #1A2D4E;
    border-radius: 10px;
    padding: 12px 18px;
    margin-bottom: 14px;
}

/* Pick-knapper — ikke valgt */
button[data-testid="baseButton-secondary"] {
    background: #152240 !important;
    color: #90B4E8 !important;
    border: 1px solid #2A4A7A !important;
    font-family: 'Barlow Condensed', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
}
button[data-testid="baseButton-secondary"]:hover {
    background: #1E3460 !important;
    border-color: #4A80D0 !important;
    color: #FFFFFF !important;
}
/* Pick-knapper — valgt */
button[data-testid="baseButton-primary"] {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "user" not in st.session_state:
    st.session_state["user"] = None
if "admin" not in st.session_state:
    st.session_state["admin"] = False

# ══════════════════════════════════════════════════════════════════════════════
# LANDING / LOGIN PAGE
# ══════════════════════════════════════════════════════════════════════════════
# Always show hero + login/logout area at top
matches     = load_matches()
users       = load_users()
special_results = load_special()

# ── Top banner ────────────────────────────────────────────────────────────────
total_decided = sum(1 for m in matches if match_result(m) is not None)

if st.session_state["user"]:
    user = st.session_state["user"]
    user_data = users.get(user, {})
    my_score = calc_points(user_data, matches, special_results)
    lb = leaderboard(users, matches, special_results)
    my_rank = next((r["rank"] for r in lb if r["name"] == user), None)

    hero_col, logout_col = st.columns([5, 1])
    with hero_col:
        st.markdown(f"""
        <div class="vm-hero">
            <div>
                <div class="vm-hero-title">⚽ VM 2026 TIPSKUPON</div>
                <div class="vm-hero-sub">🇺🇸 USA · 🇨🇦 Canada · 🇲🇽 Mexico &nbsp;·&nbsp; 11. jun – 19. jul 2026</div>
            </div>
            <div style='display:flex;gap:32px;align-items:center;'>
                <div style='text-align:center;'>
                    <div class="vm-hero-user">👤 {user}</div>
                    <div style='font-size:0.8rem;color:#8A9AB8;'>{'🥇 #'+str(my_rank)+' af '+str(len(lb)) if my_rank else 'Ikke rangeret'}</div>
                </div>
                <div style='text-align:center;'>
                    <div style='font-family:Barlow Condensed,sans-serif;font-size:2rem;font-weight:900;color:#F5A623;line-height:1;'>{my_score['pts']:.1f}p</div>
                    <div style='font-size:0.78rem;color:#8A9AB8;'>{my_score['correct']}/{total_decided} rigtige</div>
                </div>
                <div style='text-align:center;'>
                    <div style='font-family:Barlow Condensed,sans-serif;font-size:1.6rem;font-weight:800;color:#00D084;line-height:1;'>{'🔥 '+str(my_score['streak']) if my_score['streak']>=2 else str(my_score['streak'])}</div>
                    <div style='font-size:0.78rem;color:#8A9AB8;'>streak</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with logout_col:
        st.markdown("<div style='padding-top:18px;'>", unsafe_allow_html=True)
        if st.button("🚪 Log ud", use_container_width=True):
            st.session_state["user"] = None
            st.session_state["admin"] = False
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
else:
    # ── Not logged in — show login/register ───────────────────────────────────
    st.markdown("""
    <div style='text-align:center;padding:32px 0 16px;'>
        <div style='font-family:Barlow Condensed,sans-serif;font-size:4rem;font-weight:900;
                    text-transform:uppercase;letter-spacing:0.06em;
                    background:linear-gradient(90deg,#F5A623,#FFD060);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1;'>
            VM 2026 TIPSKUPON
        </div>
        <div style='font-size:1.05rem;color:#B0BED8;margin-top:8px;'>
            🇺🇸 USA · 🇨🇦 Canada · 🇲🇽 Mexico &nbsp;|&nbsp; 11. juni – 19. juli 2026
        </div>
        <div style='font-size:0.9rem;color:#8A9AB8;margin-top:4px;'>
            Tip alle 72 gruppekampe — point = odds ved korrekt gæt
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_r = st.columns(2, gap="large")

    with col_l:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<div class="login-card-title">🔑 Log ind</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-card-sub">Allerede oprettet? Log ind herunder.</div>', unsafe_allow_html=True)
        li_name = st.text_input("Brugernavn", key="li_name", placeholder="Dit navn")
        li_pw   = st.text_input("Adgangskode", key="li_pw", type="password", placeholder="••••••••")
        if st.button("Log ind →", type="primary", use_container_width=True, key="li_btn"):
            n = li_name.strip()
            if not n or not li_pw:
                st.error("Udfyld navn og adgangskode.")
            elif n not in users:
                st.error("Bruger ikke fundet. Opret dig til højre.")
            elif users[n].get("password_hash") != hash_pw(li_pw):
                st.error("Forkert adgangskode.")
            else:
                st.session_state["user"] = n
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col_r:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown('<div class="login-card-title">✨ Tilmeld dig</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-card-sub">Ny bruger? Opret dig og deltag i konkurrencen.</div>', unsafe_allow_html=True)
        reg_name  = st.text_input("Vælg brugernavn", key="reg_name", placeholder="f.eks. Jan")
        reg_pw1   = st.text_input("Vælg adgangskode", key="reg_pw1", type="password", placeholder="••••••••")
        reg_pw2   = st.text_input("Gentag adgangskode", key="reg_pw2", type="password", placeholder="••••••••")
        if st.button("Opret konto →", type="primary", use_container_width=True, key="reg_btn"):
            n = reg_name.strip()
            if not n:
                st.error("Skriv et brugernavn.")
            elif not reg_pw1:
                st.error("Vælg en adgangskode.")
            elif reg_pw1 != reg_pw2:
                st.error("Adgangskoderne er ikke ens.")
            elif n in users:
                st.error(f"Brugernavnet '{n}' er allerede taget.")
            else:
                users[n] = {
                    "password_hash": hash_pw(reg_pw1),
                    "joined": datetime.now(timezone.utc).isoformat(),
                    "predictions": {},
                    "special": {},
                }
                save_users(users)
                st.session_state["user"] = n
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # Show public leaderboard even when not logged in
    lb = leaderboard(users, matches, special_results)
    if lb:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="group-header">🏆 Aktuel stilling</div>', unsafe_allow_html=True)
        for r in lb[:10]:
            rank_icon = {1:"🥇",2:"🥈",3:"🥉"}.get(r["rank"], f"#{r['rank']}")
            row_cls = {1:"top1",2:"top2",3:"top3"}.get(r["rank"],"")
            st.markdown(f"""
            <div class="lb-row {row_cls}">
                <div class="lb-rank">{rank_icon}</div>
                <div class="lb-name">{r['name']}</div>
                <div class="lb-stat"><b>{r['n_picked']}</b>tips</div>
                <div class="lb-stat"><b>{r['win_rate']:.0f}%</b>rigtige</div>
                <div class="lb-pts">{r['pts']:.1f}p</div>
            </div>
            """, unsafe_allow_html=True)
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# MAIN TABS (logged in)
# ══════════════════════════════════════════════════════════════════════════════
tab_lb, tab_tips, tab_alle, tab_mine, tab_admin = st.tabs([
    "🏆  STILLING",
    "⚽  AFGIV TIPS",
    "👥  ALLE TIPS",
    "📊  MINE TIPS",
    "🔐  ADMIN",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — STILLING
# ══════════════════════════════════════════════════════════════════════════════
with tab_lb:
    lb = leaderboard(users, matches, special_results)
    if not lb:
        st.info("Ingen deltagere endnu.")
    else:
        st.markdown(f"<div style='color:#8A9AB8;font-size:0.82rem;margin-bottom:12px;text-transform:uppercase;letter-spacing:0.07em;'>{len(lb)} deltagere &nbsp;·&nbsp; {total_decided} kampe afgjort &nbsp;·&nbsp; {len(matches)-total_decided} kommende</div>", unsafe_allow_html=True)

        for r in lb:
            rank_icon = {1:"🥇",2:"🥈",3:"🥉"}.get(r["rank"], f"#{r['rank']}")
            row_cls = {1:"top1",2:"top2",3:"top3"}.get(r["rank"],"")
            if r["name"] == user: row_cls += " me"
            streak_html = f"<span style='color:#FF8C00;font-size:1rem;'>🔥 {r['streak']}</span>" if r["streak"] >= 2 else ""
            me_tag = f"<span style='color:#4A9EFF;font-size:0.75rem;font-weight:600;'>(dig)</span>" if r["name"] == user else ""
            st.markdown(f"""
            <div class="lb-row {row_cls}">
                <div class="lb-rank">{rank_icon}</div>
                <div class="lb-name">{r['name']} {me_tag}</div>
                <div class="lb-stat"><b>{r['n_picked']}</b>tips</div>
                <div class="lb-stat"><b>{r['win_rate']:.0f}%</b>hit rate</div>
                <div class="lb-stat"><b>{r['best_streak']}</b>best streak</div>
                <div class="lb-stat"><b>{r['best_win']:.1f}</b>bedste</div>
                <div style='flex:1;text-align:center;'>{streak_html}</div>
                <div class="lb-pts">{r['pts']:.1f}p</div>
            </div>
            """, unsafe_allow_html=True)

        # Fun awards
        if len(lb) >= 2:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="group-header">🎖️ Specielle priser</div>', unsafe_allow_html=True)
            boldest = max(lb, key=lambda r: r["avg_odds_all"] if r["n_picked"] > 0 else 0)
            safest  = min((r for r in lb if r["n_picked"] > 0), key=lambda r: r["avg_odds_all"], default=lb[0])
            hottest = max(lb, key=lambda r: r["streak"])
            legend  = max(lb, key=lambda r: r["best_win"])
            lucky   = max(lb, key=lambda r: r["correct"] if r["n_picked"] > 0 else 0)

            ac1, ac2 = st.columns(2)
            awards = [
                ("🦁", "Modigste tipper",       boldest["name"], f"Gennemsnits-odds: {boldest['avg_odds_all']:.2f}"),
                ("🔥", "Varmeste streak",        hottest["name"], f"{hottest['streak']} rigtige i træk"),
                ("🧠", "Mest forsigtig",          safest["name"],  f"Gennemsnits-odds: {safest['avg_odds_all']:.2f}"),
                ("💎", "Største enkeltgevinst",   legend["name"],  f"{legend['best_win']:.2f} point på én kamp"),
                ("🍀", "Flest rigtige",           lucky["name"],   f"{lucky['correct']} korrekte tips"),
            ]
            for i, (icon, title, name, sub) in enumerate(awards):
                col = ac1 if i % 2 == 0 else ac2
                col.markdown(f"""
                <div class="award-card">
                    <div class="award-icon">{icon}</div>
                    <div>
                        <div class="award-title">{title}</div>
                        <div class="award-name">{name}</div>
                        <div class="award-sub">{sub}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

        with st.expander("ℹ️ Pointsystem"):
            st.markdown("""
            **Gruppespil:** Korrekt 1/X/2 → du får kampens odds som point.
            F.eks. Brazil vinder til odds 1.55 → **1.55 point**.

            | Slutrunde | Point |
            |---|---|
            | Verdensmester | **10** |
            | 2. plads | **6** |
            | 3. plads | **4** |
            | 4. plads | **3** |
            | Topscorer | **8** |
            """)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — AFGIV TIPS
# ══════════════════════════════════════════════════════════════════════════════
with tab_tips:
    preds = user_data.get("predictions", {})
    n_total  = len(matches)
    n_picked = sum(1 for m in matches if m["id"] in preds)
    pct = n_picked / n_total * 100 if n_total else 0

    col_prog, col_save = st.columns([4, 1])
    with col_prog:
        st.markdown(f"""
        <div class="prog-wrap">
            <div style='display:flex;justify-content:space-between;margin-bottom:5px;'>
                <span style='font-family:Barlow Condensed,sans-serif;font-weight:700;text-transform:uppercase;font-size:0.82rem;letter-spacing:0.08em;color:#8A9AB8;'>Tips afgivet</span>
                <span style='font-family:Barlow Condensed,sans-serif;font-weight:800;font-size:0.95rem;color:#F5A623;'>{n_picked}/{n_total}</span>
            </div>
            <div style='background:#060C18;border-radius:4px;height:7px;overflow:hidden;'>
                <div style='background:linear-gradient(90deg,#1E88E5,#F5A623);height:100%;width:{pct:.0f}%;border-radius:4px;transition:width 0.3s;'></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    save_clicked = col_save.button("💾 Gem alle", type="primary", use_container_width=True)

    groups = sorted(set(m["group"] for m in matches))
    new_preds = dict(preds)
    changes_made = False

    for grp in groups:
        st.markdown(f'<div class="group-header">Gruppe {grp}</div>', unsafe_allow_html=True)
        for m in sorted([x for x in matches if x["group"] == grp], key=lambda m: (m["matchday"], m["date"])):
            res = match_result(m)
            cur_pick = new_preds.get(m["id"])
            dt = datetime.fromisoformat(m["date"]).strftime("%-d. %b %H:%M")
            is_finished = res is not None

            # Border color based on pick/result
            if is_finished and cur_pick:
                border = "#00D084" if cur_pick.lower() == res.lower() else "#FF4757"
                bg     = "#071A0F" if cur_pick.lower() == res.lower() else "#190707"
            elif cur_pick:
                border = {"1":"#4A9EFF","x":"#C084FC","2":"#FF6B6B"}.get(cur_pick, "#1A2D4E")
                bg = "#0D1526"
            else:
                border = "#1A2D4E"
                bg = "#0D1526"

            if is_finished:
                # Afgjort kamp — samme layout som "Mine Tips"
                pick_name   = {"1": m["home"], "x": "Uafgjort", "2": m["away"]}.get(cur_pick, "Ikke tippet") if cur_pick else "—"
                result_name = {"1": m["home"], "x": "Uafgjort", "2": m["away"]}.get(res, "?")
                correct = cur_pick and cur_pick.lower() == res.lower()
                earned  = round(m.get(f"odds_{cur_pick}", 0), 2) if correct else 0
                color   = "#00D084" if correct else ("#FF4757" if cur_pick else "#3A4A60")
                icon    = "✅" if correct else ("❌" if cur_pick else "—")
                pts_str = f"+{earned:.2f}p" if correct else ("0p" if cur_pick else "—")
                pick_color = "#7AB4FF" if cur_pick else "#3A4A60"
                st.markdown(f"""<div style='background:#0D1526;border:1px solid #1A2D4E;border-left:4px solid {color};border-radius:10px;padding:10px 16px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;'><div><div style='font-family:Barlow Condensed,sans-serif;font-weight:700;font-size:1rem;color:#FFFFFF;'>{m['home']} vs {m['away']}</div><div style='color:#8A9AB8;font-size:0.78rem;'>Gruppe {m['group']} &nbsp;·&nbsp; {dt}</div></div><div style='display:flex;gap:20px;align-items:center;'><div style='text-align:center;'><div style='font-size:0.68rem;color:#8A9AB8;text-transform:uppercase;'>Dit tip</div><div style='color:{pick_color};font-weight:700;font-size:0.95rem;'>{pick_name}</div></div><div style='text-align:center;'><div style='font-size:0.68rem;color:#8A9AB8;text-transform:uppercase;'>Resultat</div><div style='color:#D0DCEE;font-weight:700;font-size:0.95rem;'>{m['home_score']}–{m['away_score']}</div></div><div style='text-align:right;min-width:72px;'><div style='font-family:Barlow Condensed,sans-serif;font-size:1.4rem;font-weight:900;color:{color};'>{icon} {pts_str}</div></div></div></div>""", unsafe_allow_html=True)
            else:
                # Ikke afgjort — info-kort + 1/X/2-knapper på samme række
                if cur_pick:
                    pick_color = {"1":"#4A9EFF","x":"#C084FC","2":"#FF6B6B"}.get(cur_pick, "#8A9AB8")
                    pick_name  = {"1": m["home"], "x": "Uafgjort", "2": m["away"]}.get(cur_pick, "")
                    right_div  = f"<div style='display:flex;align-items:center;gap:10px;flex-shrink:0;'><span style='color:{pick_color};font-size:0.85rem;font-weight:600;white-space:nowrap;'>→ {pick_name}</span></div>"
                else:
                    right_div = ""

                col_info, bc1, bcx, bc2 = st.columns([5, 1, 1, 1])
                with col_info:
                    st.markdown(f"""<div style='background:{bg};border:1px solid #1A2D4E;border-left:4px solid {border};border-radius:10px;padding:8px 14px;display:flex;justify-content:space-between;align-items:center;min-height:58px;'><div><div style='font-size:0.70rem;color:#8A9AB8;text-transform:uppercase;letter-spacing:0.06em;'>Gruppe {grp} &nbsp;·&nbsp; MD{m['matchday']} &nbsp;·&nbsp; {dt}</div><div style='font-family:Barlow Condensed,sans-serif;font-size:1.1rem;font-weight:700;color:#FFFFFF;margin-top:2px;text-transform:uppercase;letter-spacing:0.03em;'>{m['home']} <span style='color:#4A6080;font-weight:400;'>vs</span> {m['away']}</div></div>{right_div}</div>""", unsafe_allow_html=True)
                for col, pick_val, odds_val in [(bc1, "1", m["odds_1"]), (bcx, "x", m["odds_x"]), (bc2, "2", m["odds_2"])]:
                    is_selected = cur_pick == pick_val
                    num_label = {"1": "1", "x": "X", "2": "2"}[pick_val]
                    if col.button(f"{num_label}  @{odds_val:.2f}", key=f"btn{pick_val}_{m['id']}",
                                  type="primary" if is_selected else "secondary",
                                  use_container_width=True):
                        new_preds[m["id"]] = pick_val
                        changes_made = True

            st.write("")

    if changes_made or save_clicked:
        users[user]["predictions"] = new_preds
        save_users(users)
        if save_clicked:
            st.success("Tips gemt!")
        st.rerun()

    # Special predictions
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="group-header">🌟 Slutrunde-forudsigelser</div>', unsafe_allow_html=True)
    st.caption("Point uddeles når turneringen er afsluttet.")

    sp = user_data.get("special", {})
    with st.form("special_form"):
        sc1, sc2 = st.columns(2)
        with sc1:
            w1 = st.selectbox("🏆 Verdensmester (10p)", ["— vælg hold —"] + ALL_TEAMS,
                               index=ALL_TEAMS.index(sp["winner"])+1 if sp.get("winner") in ALL_TEAMS else 0)
            w2 = st.selectbox("🥈 2. plads (6p)", ["— vælg hold —"] + ALL_TEAMS,
                               index=ALL_TEAMS.index(sp["second"])+1 if sp.get("second") in ALL_TEAMS else 0)
            w3 = st.selectbox("🥉 3. plads (4p)", ["— vælg hold —"] + ALL_TEAMS,
                               index=ALL_TEAMS.index(sp["third"])+1 if sp.get("third") in ALL_TEAMS else 0)
        with sc2:
            w4 = st.selectbox("4️⃣ 4. plads (3p)", ["— vælg hold —"] + ALL_TEAMS,
                               index=ALL_TEAMS.index(sp["fourth"])+1 if sp.get("fourth") in ALL_TEAMS else 0)
            scorer = st.text_input("⚽ Topscorer (8p)", value=sp.get("top_scorer",""), placeholder="f.eks. Kylian Mbappé")
        if st.form_submit_button("💾 Gem slutrunde-tips", type="primary"):
            users[user]["special"] = {
                "winner":     w1 if w1 != "— vælg hold —" else "",
                "second":     w2 if w2 != "— vælg hold —" else "",
                "third":      w3 if w3 != "— vælg hold —" else "",
                "fourth":     w4 if w4 != "— vælg hold —" else "",
                "top_scorer": scorer.strip(),
            }
            save_users(users)
            st.success("Slutrunde-tips gemt!")
            st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — ALLE TIPS
# ══════════════════════════════════════════════════════════════════════════════
with tab_alle:
    all_users = list(users.keys())
    if not all_users:
        st.info("Ingen deltagere endnu.")
    else:
        # Filter controls
        fc1, fc2, fc3 = st.columns([2, 2, 3])
        grp_filter = fc1.selectbox("Gruppe", ["Alle grupper"] + [f"Gruppe {g}" for g in sorted(set(m["group"] for m in matches))], key="alle_grp")
        md_filter  = fc2.selectbox("Spilledag", ["Alle dage"] + [f"Matchday {d}" for d in sorted(set(m["matchday"] for m in matches))], key="alle_md")
        show_only  = fc3.selectbox("Vis kampe", ["Alle kampe", "Kun afgjorte", "Kun kommende"], key="alle_show")

        filtered = matches
        if grp_filter != "Alle grupper":
            g = grp_filter.replace("Gruppe ", "")
            filtered = [m for m in filtered if m["group"] == g]
        if md_filter != "Alle dage":
            d = int(md_filter.replace("Matchday ", ""))
            filtered = [m for m in filtered if m["matchday"] == d]
        if show_only == "Kun afgjorte":
            filtered = [m for m in filtered if match_result(m) is not None]
        elif show_only == "Kun kommende":
            filtered = [m for m in filtered if match_result(m) is None]
        filtered.sort(key=lambda m: (m["group"], m["matchday"], m["date"]))

        if not filtered:
            st.info("Ingen kampe matcher filtret.")
        else:
            def pick_badge(pick, res):
                if not pick:
                    return '<span class="pick-badge pick-none">—</span>'
                label = {"1": "1", "x": "X", "2": "2"}.get(pick, pick.upper())
                if res is not None:
                    css = "pick-correct" if pick.lower() == res.lower() else "pick-wrong"
                else:
                    css = f"pick-{pick}"
                return f'<span class="pick-badge {css}">{label}</span>'

            # Build table HTML
            th_cells = '<th style="text-align:left;">Kamp</th><th>Grp</th><th>Res.</th>'
            for u in all_users:
                me = " 👤" if u == user else ""
                th_cells += f'<th>{u}{me}</th>'

            rows_html = ""
            for m in filtered:
                res = match_result(m)
                dt  = datetime.fromisoformat(m["date"]).strftime("%-d. %b")
                res_str = f"{m['home_score']}–{m['away_score']}" if res else "—"
                res_color = "#8A9AB8" if not res else "#F5A623"
                rows_html += f"""<tr>
                    <td>
                        <div class="tips-match-name">{m['home']} vs {m['away']}</div>
                        <div class="tips-match-meta">{dt} · MD{m['matchday']}</div>
                    </td>
                    <td style="text-align:center;color:#8A9AB8;font-size:0.85rem;font-weight:700;">{m['group']}</td>
                    <td style="text-align:center;color:{res_color};font-family:Barlow Condensed,sans-serif;font-weight:700;">{res_str}</td>"""
                for u in all_users:
                    p = users[u].get("predictions", {}).get(m["id"])
                    rows_html += f'<td style="text-align:center;">{pick_badge(p, res)}</td>'
                rows_html += "</tr>"

            # Points summary row
            sum_html = '<tr style="border-top:2px solid #1A3A6E;">'
            sum_html += '<td colspan="3" style="font-family:Barlow Condensed,sans-serif;font-weight:800;font-size:0.9rem;color:#F5A623;text-transform:uppercase;letter-spacing:0.07em;padding:8px 10px;">TOTAL POINT</td>'
            for u in all_users:
                s = calc_points(users[u], matches, special_results)
                me_style = "color:#F5A623;" if u == user else "color:#D0DCEE;"
                sum_html += f'<td style="text-align:center;font-family:Barlow Condensed,sans-serif;font-weight:900;font-size:1.1rem;{me_style}">{s["pts"]:.1f}</td>'
            sum_html += "</tr>"

            st.markdown(f"""
            <div style='overflow-x:auto;'>
                <table class="tips-table">
                    <thead><tr>{th_cells}</tr></thead>
                    <tbody>{rows_html}{sum_html}</tbody>
                </table>
            </div>
            <div style='margin-top:10px;display:flex;gap:16px;font-size:0.8rem;color:#8A9AB8;'>
                <span><span class="pick-badge pick-1">1</span> Hjemme vinder</span>
                <span><span class="pick-badge pick-x">X</span> Uafgjort</span>
                <span><span class="pick-badge pick-2">2</span> Ude vinder</span>
                <span><span class="pick-badge pick-correct">✓</span> Korrekt</span>
                <span><span class="pick-badge pick-wrong">✗</span> Forkert</span>
                <span><span class="pick-badge pick-none">—</span> Ikke tippet</span>
            </div>
            """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — MINE TIPS
# ══════════════════════════════════════════════════════════════════════════════
with tab_mine:
    s = my_score
    mc1, mc2, mc3, mc4, mc5 = st.columns(5)
    for col, val, lbl in [
        (mc1, f"{s['pts']:.1f}p",         "Total point"),
        (mc2, f"{s['correct']}/{s['total_decided']}", "Rigtige tips"),
        (mc3, f"{s['win_rate']:.0f}%",     "Hit rate"),
        (mc4, f"🔥 {s['streak']}",          "Aktuel streak"),
        (mc5, f"{s['best_win']:.2f}p",     "Bedste gevinst"),
    ]:
        col.markdown(f'<div class="stat-card"><div class="stat-val">{val}</div><div class="stat-lbl">{lbl}</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    preds = user_data.get("predictions", {})
    finished = sorted([m for m in matches if match_result(m) is not None], key=lambda m: m["date"], reverse=True)
    upcoming = sorted([m for m in matches if match_result(m) is None and m["id"] in preds], key=lambda m: m["date"])

    sp = user_data.get("special", {})
    if any(v for v in sp.values()):
        st.markdown('<div class="group-header">🌟 Dine slutrunde-tips</div>', unsafe_allow_html=True)
        sp_items = [
            ("🏆","Verdensmester","winner",10),("🥈","2. plads","second",6),
            ("🥉","3. plads","third",4),("4️⃣","4. plads","fourth",3),("⚽","Topscorer","top_scorer",8),
        ]
        spc1, spc2 = st.columns(2)
        for i, (icon, lbl, key, pts) in enumerate(sp_items):
            col = spc1 if i % 2 == 0 else spc2
            val = sp.get(key, "—")
            result_val = special_results.get(key)
            if result_val:
                if val.strip().lower() == result_val.strip().lower():
                    status_part = f"<span style='color:#00D084;font-weight:700;'>✅ +{pts}p</span>"
                else:
                    status_part = f"<span style='color:#FF4757;font-size:0.82rem;'>❌ ({result_val})</span>"
            else:
                status_part = ""
            right_div = f"<div style='display:flex;gap:10px;align-items:center;'><span style='font-weight:700;color:#FFFFFF;'>{val or '—'}</span>{status_part}</div>"
            col.markdown(f"""<div style='background:#0D1526;border:1px solid #1A2D4E;border-radius:10px;padding:10px 16px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;'><div><span style='margin-right:6px;'>{icon}</span><span style='color:#8A9AB8;font-size:0.8rem;text-transform:uppercase;'>{lbl}</span></div>{right_div}</div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if finished:
        st.markdown('<div class="group-header">✅ Afgjorte kampe</div>', unsafe_allow_html=True)
        for m in finished:
            res = match_result(m)
            pick = preds.get(m["id"])
            if not pick:
                continue
            correct = pick.lower() == res.lower()
            earned = round(m.get(f"odds_{pick}", 0), 2) if correct else 0
            pick_name   = {"1": m["home"], "x": "Uafgjort", "2": m["away"]}.get(pick,"?")
            result_name = {"1": m["home"], "x": "Uafgjort", "2": m["away"]}.get(res,"?")
            dt = datetime.fromisoformat(m["date"]).strftime("%-d. %b")
            color = "#00D084" if correct else "#FF4757"
            icon = "✅" if correct else "❌"
            st.markdown(f"""
            <div style='background:#0D1526;border:1px solid #1A2D4E;border-left:4px solid {color};
                        border-radius:10px;padding:10px 16px;margin-bottom:6px;
                        display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;'>
                <div>
                    <div style='font-family:Barlow Condensed,sans-serif;font-weight:700;font-size:1rem;color:#FFFFFF;'>
                        {m['home']} vs {m['away']}
                    </div>
                    <div style='color:#8A9AB8;font-size:0.78rem;'>Gruppe {m['group']} · {dt}</div>
                </div>
                <div style='display:flex;gap:20px;align-items:center;'>
                    <div style='text-align:center;'>
                        <div style='font-size:0.68rem;color:#8A9AB8;text-transform:uppercase;'>Dit tip</div>
                        <div style='color:#7AB4FF;font-weight:700;font-size:0.95rem;'>{pick_name}</div>
                    </div>
                    <div style='text-align:center;'>
                        <div style='font-size:0.68rem;color:#8A9AB8;text-transform:uppercase;'>Resultat</div>
                        <div style='color:#D0DCEE;font-weight:700;font-size:0.95rem;'>{m['home_score']}–{m['away_score']}</div>
                    </div>
                    <div style='text-align:right;min-width:72px;'>
                        <div style='font-family:Barlow Condensed,sans-serif;font-size:1.4rem;font-weight:900;color:{color};'>
                            {icon} {f"+{earned:.2f}p" if correct else "0p"}
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    if upcoming:
        st.markdown('<div class="group-header">⏳ Kommende (dine tips)</div>', unsafe_allow_html=True)
        for m in upcoming:
            pick = preds.get(m["id"])
            pick_name = {"1": m["home"], "x": "Uafgjort", "2": m["away"]}.get(pick,"?")
            odds = m.get(f"odds_{pick}", 0)
            dt = datetime.fromisoformat(m["date"]).strftime("%-d. %b %H:%M")
            pick_color = {"1":"#4A9EFF","x":"#C084FC","2":"#FF6B6B"}.get(pick,"#8A9AB8")
            st.markdown(f"""
            <div style='background:#0D1526;border:1px solid #1A2D4E;border-left:4px solid {pick_color};
                        border-radius:10px;padding:10px 16px;margin-bottom:6px;
                        display:flex;justify-content:space-between;align-items:center;'>
                <div>
                    <div style='font-family:Barlow Condensed,sans-serif;font-weight:700;font-size:1rem;color:#FFFFFF;'>
                        {m['home']} vs {m['away']}
                    </div>
                    <div style='color:#8A9AB8;font-size:0.78rem;'>Gruppe {m['group']} · {dt}</div>
                </div>
                <div style='display:flex;gap:16px;align-items:center;'>
                    <div style='color:{pick_color};font-weight:700;font-size:0.95rem;'>{pick_name}</div>
                    <div style='color:#F5A623;font-family:Barlow Condensed,sans-serif;font-weight:800;font-size:1.1rem;'>@ {odds:.2f}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — ADMIN
# ══════════════════════════════════════════════════════════════════════════════
with tab_admin:
    if not st.session_state["admin"]:
        pw = st.text_input("Admin adgangskode", type="password", key="admin_pw")
        if st.button("Login som admin", key="admin_login"):
            if pw == ADMIN_PW:
                st.session_state["admin"] = True
                st.rerun()
            else:
                st.error("Forkert adgangskode")
    else:
        st.success("✅ Logget ind som admin")
        a_tab1, a_tab2, a_tab3 = st.tabs(["📋 Resultater", "💹 Odds", "🔄 Live data"])

        with a_tab1:
            st.subheader("Indtast kampresultater")
            ml = load_matches()
            gf = st.selectbox("Gruppe", ["Alle"] + sorted(set(m["group"] for m in ml)), key="adm_grp")
            for m in ml:
                if gf != "Alle" and m["group"] != gf: continue
                dt = datetime.fromisoformat(m["date"]).strftime("%-d. %b")
                icon = "✅" if m["home_score"] is not None else "⏳"
                with st.expander(f"{icon} Grp {m['group']} MD{m['matchday']} · {m['home']} vs {m['away']} ({dt})"):
                    ac1, ac2, ac3 = st.columns(3)
                    hs = ac1.number_input(f"{m['home']}", min_value=0, max_value=20,
                                          value=int(m["home_score"]) if m["home_score"] is not None else 0,
                                          key=f"hs_{m['id']}")
                    as_ = ac2.number_input(f"{m['away']}", min_value=0, max_value=20,
                                           value=int(m["away_score"]) if m["away_score"] is not None else 0,
                                           key=f"as_{m['id']}")
                    status = ac3.selectbox("Status", ["upcoming","live","finished"],
                                           index=["upcoming","live","finished"].index(m.get("status","upcoming")),
                                           key=f"st_{m['id']}")
                    if st.button("Gem", key=f"sv_{m['id']}"):
                        for mm in ml:
                            if mm["id"] == m["id"]:
                                mm["home_score"] = hs; mm["away_score"] = as_; mm["status"] = status
                        save_matches(ml); st.success("Gemt!"); st.rerun()

            st.divider()
            st.subheader("Slutrunde-resultater")
            sp_r = load_special()
            with st.form("sp_res_form"):
                sr1, sr2 = st.columns(2)
                with sr1:
                    sw  = st.selectbox("Verdensmester", ["— ikke afgjort —"]+ALL_TEAMS, index=ALL_TEAMS.index(sp_r["winner"])+1 if sp_r.get("winner") in ALL_TEAMS else 0)
                    ss  = st.selectbox("2. plads", ["— ikke afgjort —"]+ALL_TEAMS, index=ALL_TEAMS.index(sp_r["second"])+1 if sp_r.get("second") in ALL_TEAMS else 0)
                    st3 = st.selectbox("3. plads", ["— ikke afgjort —"]+ALL_TEAMS, index=ALL_TEAMS.index(sp_r["third"])+1 if sp_r.get("third") in ALL_TEAMS else 0)
                with sr2:
                    s4  = st.selectbox("4. plads", ["— ikke afgjort —"]+ALL_TEAMS, index=ALL_TEAMS.index(sp_r["fourth"])+1 if sp_r.get("fourth") in ALL_TEAMS else 0)
                    ssc = st.text_input("Topscorer", value=sp_r.get("top_scorer",""))
                if st.form_submit_button("Gem", type="primary"):
                    save_special({"winner": sw if sw!="— ikke afgjort —" else None, "second": ss if ss!="— ikke afgjort —" else None,
                                  "third": st3 if st3!="— ikke afgjort —" else None, "fourth": s4 if s4!="— ikke afgjort —" else None,
                                  "top_scorer": ssc.strip() or None})
                    st.success("Gemt!"); st.rerun()

        with a_tab2:
            st.subheader("Opdater odds")
            ml = load_matches()
            gf2 = st.selectbox("Gruppe", ["Alle"]+sorted(set(m["group"] for m in ml)), key="odds_grp2")
            for m in ml:
                if gf2 != "Alle" and m["group"] != gf2: continue
                if m.get("status") == "finished": continue
                with st.expander(f"{m['home']} vs {m['away']} (Gruppe {m['group']})"):
                    oc1,oc2,oc3 = st.columns(3)
                    o1 = oc1.number_input("Odds 1", 1.0, 200.0, float(m["odds_1"]), 0.05, format="%.2f", key=f"o1_{m['id']}")
                    ox = oc2.number_input("Odds X", 1.0, 200.0, float(m["odds_x"]), 0.05, format="%.2f", key=f"ox_{m['id']}")
                    o2 = oc3.number_input("Odds 2", 1.0, 200.0, float(m["odds_2"]), 0.05, format="%.2f", key=f"o2_{m['id']}")
                    if st.button("Opdater", key=f"uo_{m['id']}"):
                        for mm in ml:
                            if mm["id"] == m["id"]:
                                mm["odds_1"] = round(o1,2); mm["odds_x"] = round(ox,2); mm["odds_2"] = round(o2,2)
                        save_matches(ml); st.success("Odds opdateret!"); st.rerun()

        with a_tab3:
            st.subheader("Hent resultater fra FIFA API")
            st.caption("Henter automatisk scores for alle afgjorte kampe fra FIFAs officielle API.")
            if st.button("🔄 Hent nu", type="primary", key="fetch_fifa"):
                import urllib.request
                url = "https://api.fifa.com/api/v3/calendar/matches?idCompetition=17&idSeason=285023&count=200&language=en-GB"
                try:
                    req = urllib.request.Request(url, headers={"Origin": "https://www.fifa.com", "Referer": "https://www.fifa.com/"})
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        live = json.loads(resp.read().decode())
                    live_map = {r["IdMatch"]: r for r in live.get("Results", [])}
                    ml = load_matches()
                    updated = 0
                    reset = 0
                    for m in ml:
                        lm = live_map.get(m["id"])
                        if not lm:
                            continue
                        status = lm.get("MatchStatus")
                        hs = lm.get("HomeTeamScore")
                        as_ = lm.get("AwayTeamScore")
                        if status == 0 and hs is not None and as_ is not None:
                            # Kamp afgjort
                            if m["home_score"] != hs or m["away_score"] != as_:
                                m["home_score"] = hs
                                m["away_score"] = as_
                                m["status"] = "finished"
                                updated += 1
                        elif status == 1 and m.get("status") == "finished":
                            # Kamp er ikke afgjort ifølge FIFA — nulstil
                            m["home_score"] = None
                            m["away_score"] = None
                            m["status"] = "upcoming"
                            reset += 1
                    save_matches(ml)
                    msg = f"✅ {updated} nye resultater hentet."
                    if reset:
                        msg += f" {reset} kampe nulstillet."
                    if updated == 0 and reset == 0:
                        msg = "Ingen ændringer — alle kampe er allerede opdaterede."
                    st.success(msg)
                    st.rerun()
                except Exception as e:
                    st.error(f"Kunne ikke hente fra FIFA: {e}")

        if st.button("🚪 Log ud af admin"):
            st.session_state["admin"] = False; st.rerun()
