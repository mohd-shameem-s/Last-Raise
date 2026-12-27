<div align="center">

<img src="static/favicon.png" alt="Last Raise logo" width="96">

# Last Raise

### The Auction Arena

**One More Bid. One More Chance.**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white)
![Neon](https://img.shields.io/badge/Neon-00E599?style=flat-square)
[![CI](https://github.com/mohd-shameem-s/Last-Raise/actions/workflows/ci.yml/badge.svg)](https://github.com/mohd-shameem-s/Last-Raise/actions/workflows/ci.yml)

A lightweight, real-time multiplayer virtual auction game built for friends, strategy and friendly competition.

[![Play Last Raise](https://img.shields.io/badge/PLAY_LAST_RAISE-7658EE?style=for-the-badge&logo=googlechrome&logoColor=white)](https://last-raise.vercel.app)
[![GitHub Releases](https://img.shields.io/badge/RELEASES-24292E?style=for-the-badge&logo=github&logoColor=white)](https://github.com/mohd-shameem-s/Last-Raise/releases)

**Virtual bids. Real excitement. No real money.**

</div>

---

## About Last Raise

Last Raise began with an Instagram reel about an auction game. I shared it with a close friend, and we started bidding against each other in chat. That experience, along with the strategy of the IPL mini auction, inspired my first full-stack project.

Create a private room, build a shared wishlist, manage your virtual wallet and compete for the winning bid. Whether on desktop or mobile, every bid is a decision and every auction is a new challenge.

## Key Features

| Area | What players can do |
| --- | --- |
| Rooms & players | Play with 2–8 players, invite friends using room codes or links, set optional passwords and track player presence. |
| Auction & wallets | Choose Classic, Rapid, IPL-style or Custom modes, customize budgets, currencies, increments and timers, and compete with server-validated bidding. |
| Wishlist & host controls | Manage categorized items with optional images and duplicate prevention. Confirm readiness, send reminders and manage players, lobby settings, pause, resume and early termination. |
| Accounts & personalization | Use guest access, registration, login or optional Google Sign-In. Choose from eight avatars, team names, logos, colours and saved light/dark themes. |
| Sessions & synchronization | Maintain unique guest identities, transfer active sessions explicitly, recover missed updates and reject stale state. |
| Chat & audio | Communicate through room chat and six floating emoji reactions. Customize five sound themes, previews, volume and supported haptics. |
| Results & rematches | Compare purchases, balances and spending, view unsold items in a separate table, export CSV results, revisit auction history and request rematches. |
| Devices & storage | Play on desktop or mobile, install the PWA on supported devices and use persistent PostgreSQL cloud storage or local SQLite. |

## Game Experience

- Four-second gavel-strike intro with logo reveal, replaying on eligible reopens after 15 minutes of inactivity.
- Synchronized five-second pre-auction countdown with an animated hourglass.
- Compact mobile controls, current-item name and thumbnail in Players and Activity tabs, and responsive results tables.
- Themed in-app readiness reminders, rematch invitations and session-transfer dialogs.
- Animated navigation, simplified invitation sharing, customizable audio and reduced-motion support.

## Application Screenshots

**Authentication** — Guest access, registration, sign-in and avatar selection.

![Last Raise authentication screen](docs/screenshots/01-authentication.png)

**Home** — Create or join a room and choose auction settings.

![Last Raise home screen](docs/screenshots/02-home.png)

**Auction lobby** — Build the wishlist, manage participants and confirm readiness.

![Last Raise auction lobby](docs/screenshots/03-lobby.png)

**Live auction arena** — Follow bids, wallets, timers, chat and reactions.

![Last Raise live auction arena](docs/screenshots/04-live-auction.png)

## Auction Modes

| Mode | Default timer | Experience |
| --- | --- | --- |
| Classic | 15 seconds | Traditional bidding |
| Rapid | 8 seconds | Fast-paced bidding |
| IPL-style | 30 seconds | Cricket-inspired auctions |
| Custom | 5–60 seconds | Configurable auction settings |

All modes use individual virtual wallets. IPL-style play does not enforce squad quotas.

## How to Play

1. Continue as a guest, sign in or register.
2. Create a room with your preferred settings, or join by code or invitation link.
3. Add items to the shared wishlist. All participating players, including the host, confirm readiness.
4. The host starts the auction. After the countdown, bid or pass while managing your wallet, and chat or react with friends.
5. Review purchases, balances and unsold items, export a CSV, return home or request a rematch.

### Auction Rules

- At least two available players, one item and readiness from all participants are required.
- Hosts can edit the starting budget and timer before the auction. Changes reset readiness.
- Every bid must meet the minimum and increment and fit the player's balance. Accepted bids reset the timer unless the item sells immediately.
- The highest bidder cannot bid again or pass until outbid. Passing applies to the current item and round.
- Unsold items receive a second opportunity. Wallet balances carry over between rounds.
- Host permissions are enforced by the server. Rematches require at least two eligible online players, and the host starts with confirmed participants.

## Sound Themes

| Theme | Style |
| --- | --- |
| Neon Pulse | Modern electronic feedback |
| Cyber Arena | Futuristic competitive sounds |
| Royal Auction | Refined auction effects |
| Arcade Rush | Energetic arcade feedback |
| Zen Flow | Soft, minimal notifications |

Toggle sound globally, adjust master volume, configure event categories and preview effects. Audio playback and vibration depend on browser and device support.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | HTML5, CSS3, vanilla JavaScript, Web Audio API and PWA |
| Backend & authentication | Python, FastAPI, Pydantic, Uvicorn, bearer sessions and optional Google OAuth |
| Data & synchronization | Neon PostgreSQL, Psycopg, SQLite, REST APIs, WebSockets and revision-based HTTP synchronization |
| Testing | pytest, HTTPX, Node.js and optional Playwright |
| Deployment & CI | Git, GitHub, GitHub Actions, Vercel, Docker, Docker Compose and Caddy |

## Application Architecture

```mermaid
flowchart TD
    A["Desktop browser"] --> C["Last Raise frontend"]
    B["Mobile browser or PWA"] --> C
    C <-->|REST API and live updates| D["FastAPI backend"]
    D --> E["Authentication"]
    D --> F["Auction engine"]
    D --> G["Room management"]
    D --> H["Database layer"]
    H --> I["Neon PostgreSQL - Cloud"]
    H --> J["SQLite - Local"]
    K["GitHub repository"] --> L["Vercel deployment"]
    L --> D
```

## Synchronization, Performance and Accessibility

Last Raise uses native CSS animations, lightweight assets, browser-generated audio and a compressed startup sound without a heavyweight frontend framework.

- Revision-based HTTP synchronization and local WebSocket delivery reconcile missed auction updates.
- Independent presence heartbeats, adaptive polling and bounded retries support connection recovery.
- Foreground resume requests fresh room state; delayed, aborted and obsolete responses are discarded.
- Millisecond countdown samples use the browser's monotonic clock, while the server remains authoritative for deadlines, bids and settlement.
- Stale state temporarily disables bidding and passing. Mutating requests are not automatically replayed.
- Consistent PostgreSQL reads, bounded connection pooling and transactional bidding reduce contention and protect auction outcomes.
- Responsive layouts support reduced motion, saved preferences, keyboard access and scrolling where necessary.

Cloud latency, cold starts, database wake-up times and mobile browser suspension can still affect responsiveness.

## Getting Started

Use Python 3.10+, Git and a modern browser. Node.js is required for build and JavaScript checks. Docker is optional.

```bash
git clone https://github.com/mohd-shameem-s/Last-Raise.git
cd Last-Raise
python -m venv .venv
```

Activate the virtual environment:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS**

```bash
source .venv/bin/activate
```

Install dependencies and start the server:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open [localhost:8000](http://localhost:8000). Local development uses SQLite when PostgreSQL is unconfigured.

### Local Network Play

On a trusted Wi-Fi network, start the server using:

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Share the host computer's local IP address and port 8000 with other players. Do not expose the development server directly to the public internet.

## Cloud Deployment

The public application uses Vercel, HTTPS and Neon PostgreSQL, with `main` as the production branch. Preview deployments can use isolated Neon branches to test changes without affecting live data.

Configure environment variables privately using `.env.example` and the deployment guide. Use separate pooled database connection strings for production and preview. Optional Google Sign-In requires a Web OAuth client and authorized origins. Never commit credentials, session secrets or local database files.

[Live application](https://last-raise.vercel.app) · [Health endpoint](https://last-raise.vercel.app/healthz) · [Source repository](https://github.com/mohd-shameem-s/Last-Raise) · [Releases](https://github.com/mohd-shameem-s/Last-Raise/releases)

## Install Last Raise as an App

- **Android:** Open the game in Chrome and choose **Install app** or **Add to Home screen** when available.
- **Desktop:** Use the install option in a compatible browser.
- **iOS:** Open the game in Safari and choose **Share → Add to Home Screen**.

Live multiplayer requires an active server connection.

## Testing

```bash
python -m pip install -r requirements-dev.txt
npm run build
python -m pytest -q
python -m py_compile main.py security.py cloud_db.py scripts/smoke_sync_load.py
```

The build includes JavaScript checks for audio, navigation, layout, startup, session handling and synchronization recovery.

With a disposable local server running, execute:

```bash
python scripts/smoke_sync.py http://127.0.0.1:8000
python scripts/smoke_sync_load.py http://127.0.0.1:8000 --players 8
python scripts/smoke_concurrency.py http://127.0.0.1:8000
python scripts/smoke_cloud.py http://127.0.0.1:8000
python scripts/smoke_presence.py http://127.0.0.1:8000
```

Optional browser checks require Playwright and a compatible Chromium browser:

```bash
python scripts/smoke_navigation.py http://127.0.0.1:8000
python scripts/smoke_last_raise.py http://127.0.0.1:8000
```

Integration and load tests create synthetic players and rooms. Use a disposable local database or isolated preview database branch, never a live database containing real player data.

### Recorded Validation Results

| Check | Result |
| --- | --- |
| Python test suite | 30 passed; one non-blocking dependency deprecation warning |
| Build and JavaScript checks | Passed |
| Python syntax and Git whitespace checks | Passed |
| Synchronization and connection recovery | Passed countdown, missed bids, pause/resume, reactions, settlement and invalid-session checks |
| Concurrent bidding | Exactly one of eight simultaneous equal bids accepted |
| Desktop and Android gameplay | Manually tested, including remote multiplayer |
| Cloud storage | Latest preview room persistence verified in Neon |

### Eight-Player Performance Measurements

| Metric | Local SQLite | Vercel + Neon preview |
| --- | ---: | ---: |
| Successful synchronization samples | 88 | 88 |
| HTTP latency (p50) | 16 ms | 203 ms |
| HTTP latency (p95) | 62 ms | 328 ms |
| Maximum HTTP latency | 78 ms | 375 ms |
| Backend room-sync processing (p95) | 31 ms | 28 ms |
| Transient poll/heartbeat failures | 0 | 0 |
| Final purchases and balances | Identical | Identical |

These measurements reflect specific test runs, not production performance guarantees. Actual results depend on network conditions, device behavior and hosting resources.

## Project Structure

```text
Last-Raise/
├── .github/workflows/ci.yml
├── docs/
│   ├── guides/           # Deployment, Neon, performance and release checklist
│   ├── releases/        # Detailed update notes
│   └── screenshots/     # Authentication, home, lobby and live arena
├── scripts/             # Build, smoke tests and icon generation
├── static/              # HTML, CSS, JS, avatars, icons, audio and PWA assets
├── tests/               # Python and JavaScript tests
├── main.py
├── security.py
├── cloud_db.py
├── requirements.txt
├── requirements-dev.txt
├── package.json
├── package-lock.json
├── neon.ts
├── vercel.json
├── Dockerfile
├── compose.yaml
├── Caddyfile
├── .env.example
├── .gitignore
└── README.md
```

## Documentation

- [Deployment guide](docs/guides/DEPLOYMENT.md) and [Neon setup](docs/guides/NEON_SETUP.md)
- [Performance guide](docs/guides/PERFORMANCE.md) and [release checklist](docs/guides/RELEASE_CHECKLIST.md)
- [Desktop and mobile layouts](docs/releases/LAYOUT_REFINEMENT.md)
- [Stability update](docs/releases/STABILITY_UPDATE.md) and [session and multiplayer update](docs/releases/SESSION_AND_MULTIPLAYER_UPDATE.md)
- [Synchronization refinement](docs/releases/SYNCHRONIZATION_REFINEMENT.md)

## Security

Last Raise uses password hashing, expiring session tokens, active-session controls, optional room passwords, origin checks, security headers and basic rate limiting. The server validates inputs, bids, balances and host permissions. Public deployments require HTTPS and private environment configuration. Independent security auditing and large-scale load testing remain future work.

## Current Limitations

- Live multiplayer requires an active server connection; latency and hosting limits may affect responsiveness.
- Audio, vibration and PWA installation vary by device and browser.
- Google Sign-In requires external configuration.
- Automatic host replacement and cross-device recovery remain areas for improvement.

## Future Roadmap

- [ ] Spectator mode, automatic bidding, mystery auctions and shared-wallet auctions
- [ ] Advanced cricket auction rules, player achievements, badges and global leaderboards
- [ ] Reusable auction templates and PDF or Excel reports
- [ ] Account recovery, automatic host replacement and improved cross-device recovery
- [ ] Scalability improvements and load testing

## Contributions

Fork the repository, create a feature branch, implement and test your changes, commit and open a pull request. Suggestions, feature requests and bug reports are welcome through [GitHub Issues](https://github.com/mohd-shameem-s/Last-Raise/issues).

## Disclaimer

Last Raise is for entertainment, friendly competition and education. All currencies, wallets, items, bids and transactions are virtual. The application does not support real-money payments, gambling or financial transactions.

## Developer

**Mohammed Shameem S** · [GitHub profile](https://github.com/mohd-shameem-s)

---

<div align="center">

<img src="static/favicon.png" alt="Last Raise" width="48">

**Last Raise — The Auction Arena**

One More Bid. One More Chance.

[Play Now](https://last-raise.vercel.app) · [Source Code](https://github.com/mohd-shameem-s/Last-Raise) · [Releases](https://github.com/mohd-shameem-s/Last-Raise/releases)

If you enjoy Last Raise, consider giving the repository a ⭐.

**Virtual bids. Real excitement. No real money.**

© 2027 Last Raise

</div>