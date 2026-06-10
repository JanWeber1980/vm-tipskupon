# ⚽ VM 2026 Tipskupon

En Streamlit-app til at tippe på VM i fodbold 2026. Brugere logger ind, afgiver 1/X/2-tips på alle 72 gruppekampe samt slutrunde-forudsigelser, og konkurrerer på en live leaderboard.

---

## Sådan virker appen

### Pointsystem
- Korrekt tip på en gruppekamp giver **oddset som point** (fx 1.85p)
- Slutrunde-forudsigelser giver bonuspoint:
  - 🏆 Verdensmester: 10p
  - 🥈 2. plads: 6p
  - 🥉 3. plads: 4p
  - 4️⃣ 4. plads: 3p
  - ⚽ Topscorer: 8p

### Faner
| Fane | Indhold |
|------|---------|
| 🏆 Stilling | Live leaderboard med point, streak og statistik |
| ⚽ Afgiv Tips | Tip alle 72 kampe + slutrunde-forudsigelser |
| 👥 Alle Tips | Oversigt over hvad alle har tippet |
| 📊 Mine Tips | Dine resultater og statistik |
| 🔐 Admin | Indtast kampresultater og administrer odds |

---

## Data

### Kampdata
- **72 gruppekampe** hentet fra FIFAs interne API (`api.fifa.com`) med sæson-ID 285023 (VM 2026)
- Gemt lokalt i `data/matches.json`

### Odds
- Hentet fra **[The Odds API](https://the-odds-api.com)** — sport: `soccer_fifa_world_cup`
- Opdateres manuelt via admin-panelet eller ved at køre opdateringsscriptet
- Kræver gratis API-nøgle fra the-odds-api.com (500 gratis kald/måned)

### Brugere og tips
- Gemt lokalt i `data/users.json` (passwords er SHA-256 hashed)
- **OBS:** Data gemmes på den computer appen kører på

---

## Krav for at køre selv

### Konti du skal oprette
| Tjeneste | Brug | Gratis? |
|----------|------|---------|
| [The Odds API](https://the-odds-api.com) | Hente opdaterede odds | ✅ Ja (500 kald/md) |
| [localhost.run](https://localhost.run) | Del appen med andre via internet | ✅ Ja |

### Software
- **Python 3.10+**
- **uv** (anbefalet) eller pip

### Installation

```bash
# Klon repo
git clone https://github.com/jan.w.ostergaard/vm-tipskupon
cd vm-tipskupon

# Opret virtuelt miljø og installér afhængigheder
python -m venv .venv
.venv/bin/pip install streamlit

# Start appen
.venv/bin/python -m streamlit run app.py
```

### Odds API-nøgle
Indsæt din nøgle i admin-panelet i appen, eller sæt den direkte i `app.py` hvor `ODDS_API_KEY` er defineret.

### Del appen med andre (samme WiFi)
```bash
.venv/bin/python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
# Del: http://DIN-IP:8501
```

### Del appen over internet (localhost.run)
```bash
# Terminal 1 — start appen
.venv/bin/python -m streamlit run app.py --server.port 8501

# Terminal 2 — åbn tunnel
ssh -R 80:localhost:8501 localhost.run
```

---

## Projektstruktur

```
vm-tipskupon/
├── app.py                  # Streamlit-app (al logik og UI)
├── start.sh                # Start-script (app + tunnel i ét)
├── requirements.txt        # Python-afhængigheder
├── data/
│   ├── matches.json        # 72 kampe med odds og resultater
│   ├── users.json          # Brugere og tips (ikke i git)
│   └── special_results.json # Slutrunde-facit
└── README.md
```

---

## Admin

Standard admin-password: `vm2026admin`

Admin-panelet bruges til at:
- Indtaste kampresultater manuelt
- Opdatere odds
- Hente live resultater automatisk fra FIFAs API med ét klik

Kan ændres med environment-variablen `ADMIN_PW`:
```bash
ADMIN_PW=mitpassword .venv/bin/python -m streamlit run app.py
```
