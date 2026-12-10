# BisonWords

Uploaded in one go.

A web word-guessing game for CSCI 375 Software Engineering. Players find a hidden word in a limited number of guesses using color-coded feedback, across four ways to play: a shared daily puzzle, Solitaire, user-made Challenges, and real-time Multiplayer races. Leaderboards and badges keep people coming back.

**Team:** Kwesi Michai, Jillian Drake, Marquez Perry, Grace Flores, Chase Medy

| Layer | Tech |
|---|---|
| Frontend | React 19 + Vite, React Router |
| Backend | Django + Django REST Framework |
| Real-time | Django Channels (websockets) |
| Auth | Firebase Authentication (Google sign-in) |
| Third-party API | Free Dictionary API (dictionaryapi.dev) for guess validation and definition hints |

## Quick start (no Firebase needed)

You need Python 3.11+ and Node 20+.

```bash
# Terminal 1: backend
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver       # http://127.0.0.1:8000 (ASGI, websockets on)

# Terminal 2: frontend
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

Open http://localhost:5173 and type any display name. With Firebase not configured, both halves fall back to **dev sign-in**, so the whole team can run it right away. To try Multiplayer by yourself, open a second browser (or an incognito window) with a different name.

## Turning on Firebase sign-in

1. In the Firebase console, create a project and turn on **Authentication > Sign-in method > Google**.
2. Frontend: copy `frontend/.env.example` to `frontend/.env.local` and fill in the web app config values.
3. Backend: go to **Project settings > Service accounts**, generate a private key, save the JSON **outside the repo**, and set `FIREBASE_CREDENTIALS=/path/to/key.json` (see `backend/.env.example`).

Once `FIREBASE_CREDENTIALS` is set, dev sign-in turns off automatically. Never commit the service account key.

## Running the tests

```bash
cd backend
python manage.py test game     # 42 tests, dictionary API is mocked
flake8                         # style check
cd ../frontend && npm run build && npm run lint
```

## Deploying (Render, free)

The whole app deploys as **one web service**: Django serves the API, the multiplayer WebSocket, and the built React app from the same address. A free Postgres database stores the data. `Dockerfile` builds it and `render.yaml` describes both pieces, so setup is a few clicks.

1. **Push this folder to GitHub** (skip if it's already in your team's repo):
   ```bash
   git init && git add . && git commit -m "BisonWords"
   git branch -M main
   git remote add origin https://github.com/<you>/bisonwords.git   # make an empty repo on github.com first
   git push -u origin main
   ```
2. Go to [render.com](https://render.com) and sign up with your GitHub account.
3. Click **New > Blueprint**, pick the repo, and click **Apply**. Render creates the `bisonwords` web service and the `bisonwords-db` database and connects them.
4. Wait for the first build to finish (about 5 to 10 minutes). Your app is live at `https://bisonwords-XXXX.onrender.com`, shown at the top of the service page.

Every push to `main` redeploys automatically.

**Free tier things to know**

- The service **sleeps after 15 minutes** with no visitors, and the first visit after that takes up to a minute to wake it. Open the link a minute before you record or present.
- The free database **expires 30 days after you create it**, which covers the 2-week grading window. Create it no earlier than you need to.
- Sign-in uses **dev sign-in** (type a name) by default, set by `ALLOW_DEV_AUTH=true`. Good enough for a class demo, but anyone can type any name.

**Turning on Google sign-in (optional)**

1. In the Firebase console, enable **Authentication > Sign-in method > Google**, and under **Authentication > Settings > Authorized domains**, add your `onrender.com` address.
2. In Render, open the `bisonwords` service, go to **Environment**, and add `FIREBASE_WEB_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID`, and `FIREBASE_APP_ID` (from Firebase **Project settings > Your apps**).
3. Under **Environment > Secret Files**, add a file named `firebase.json` containing your service account key, then add `FIREBASE_CREDENTIALS=/etc/secrets/firebase.json`.
4. Set `ALLOW_DEV_AUTH` to `false` and save. Render redeploys, and the sign-in page switches to Google.

## How the PRD maps to the code

| Requirement | Where |
|---|---|
| FR1 Firebase sign-in | `backend/game/auth.py`, `frontend/src/lib/auth.jsx` |
| FR2 Solitaire | `POST /api/games/`, `frontend/src/pages/Solitaire.jsx` |
| FR3 Shared daily puzzle | `daily_pick()` in `services/words.py`, `pages/Daily.jsx` |
| FR4 Dictionary API validation | `services/dictionary.py` (cached per word) |
| FR5 Color-coded feedback | `services/feedback.py` (handles repeated letters) |
| FR6 Hints with point cost | `take_hint()` in `services/gameplay.py` |
| FR7 Reveal answer | `reveal()` in `services/gameplay.py` |
| FR8 Create and publish challenges | `POST /api/challenges/`, `pages/ChallengeNew.jsx` |
| FR9 Per-challenge leaderboard and history | `/api/challenges/<id>/leaderboard/` |
| FR10 Real-time multiplayer | `services/matches.py`, `game/consumers.py`, `pages/MatchRoom.jsx` |
| FR11 Rank by guesses, then time | `standings()` in `services/matches.py` |
| FR12 Global leaderboards | `/api/leaderboard/?mode=...`, `pages/Leaderboard.jsx` |
| FR13 Badges | `services/badges.py`, `pages/Profile.jsx` |
| FR14 Filter challenges by category | `/api/challenges/?category=...` |
| FR15 React, desktop and mobile | `frontend/` (responsive down to 360px) |
| FR16 Django backend | `backend/` |

## Game rules

- **Guesses:** 6 by default. Challenge creators pick 3 to 10.
- **Feedback:** green means right letter, right spot. Gold means the letter is in the word somewhere else. Gray means it's not in the word (or every copy is already accounted for).
- **Scoring a win:** 100 points, plus 15 for each unused guess, minus 20 per hint, never less than 10. A loss is 0. Revealing the answer is −10.
- **Hints (up to 3):** a challenge's own clues come first, then the dictionary definition, then a letter in a spot you haven't solved.
- **Daily:** same word for everyone, once per day. Wins build a streak, a loss or reveal resets it.
- **Challenges:** one attempt per player. Creators can't play their own.
- **Multiplayer:** the host shares a 5-character room code and starts the race. No hints or reveals. Solvers rank by fewest guesses, then fastest time. Placement bonus: +50, +30, +15, then +5. Opponents see your colors live but never your letters.

## API reference

All endpoints are under `/api/` and need `Authorization: Bearer <Firebase ID token>` (or `Dev <name>` locally) unless marked public.

| Method | Path | What it does |
|---|---|---|
| GET | `config/` | Firebase web config, or null if not set (public) |
| GET | `categories/` | Category list (public) |
| GET | `badges/` | All badge definitions (public) |
| GET, PATCH | `me/` | Profile, stats, badges; PATCH `{display_name}` |
| GET, POST | `games/` | Recent games; POST `{mode: "solitaire", category}` or `{mode: "daily"}` |
| GET | `games/<id>/` | One game. The word is hidden until it ends |
| POST | `games/<id>/guess/` | `{word}` |
| POST | `games/<id>/hint/` | Next hint |
| POST | `games/<id>/reveal/` | Give up and show the word |
| GET | `daily/` | Today's results across all players |
| GET, POST | `challenges/` | List (`?category=`, `?mine=1`, `?q=`) or create |
| GET, DELETE | `challenges/<id>/` | Detail, or delete (creator only) |
| POST | `challenges/<id>/play/` | Start or resume your attempt |
| GET | `challenges/<id>/leaderboard/` | Ranked attempts with guess history |
| POST | `matches/` | Create a room `{category}` |
| GET | `matches/<code>/` | Room state |
| POST | `matches/<code>/join/` | Join before the race starts |
| POST | `matches/<code>/start/` | Host starts the race |
| GET | `leaderboard/` | `?mode=all\|daily\|solitaire\|challenge\|multiplayer` and `?category=` (public) |

Websocket: `/ws/matches/<code>/?token=<token>` pushes `{type: "state", state}` whenever the room changes. The page falls back to polling every 3 seconds if the socket drops.

## Project layout

```
backend/
  config/            settings, URLs, ASGI (websocket routing)
  game/
    models.py        Profile, Game, Guess, Challenge, Match, UserBadge, DictionaryEntry
    services/        game rules, kept out of the views so they're easy to test
      feedback.py    green/gold/gray scoring
      dictionary.py  third-party API wrapper with caching
      gameplay.py    guesses, hints, reveals, scoring, streaks
      matches.py     multiplayer rooms and live broadcasts
      badges.py      badge rules
      words.py       word banks per category, daily word picker
    views.py, urls.py, consumers.py, auth.py
    tests/           42 tests
frontend/
  src/
    lib/             API client, Firebase, auth context
    components/      Board, Keyboard, GameView, Toast
    pages/           one file per screen
```

## Notes for the team

- **Data storage:** game data lives in Django's database (SQLite locally, swap in Postgres for deployment). Firebase handles sign-in only. The 1-pager mentioned Firestore for storage; keeping data in Django gives us real models, migrations, and admin pages (`/admin/` after `python manage.py createsuperuser`). If the team wants Firestore instead, the change is contained to the models and views.
- **Dictionary outages:** if the API is unreachable, guesses are accepted by default so play isn't blocked. Set `DICTIONARY_FAIL_OPEN=false` to reject them instead.
- **Adding words:** edit the lists in `backend/game/services/words.py` (uppercase, 4 to 8 letters).
- **Running more than one server process:** install `channels-redis` and set `REDIS_URL`. The free Render setup uses one process, so it isn't needed there.
