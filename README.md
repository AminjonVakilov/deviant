# DEVIANT — Private URL Shortener

A fast, privacy-focused URL shortening service built with **FastAPI**, **PostgreSQL**, and **Docker**. Designed with a high-contrast dark/light interface, instant QR code generation, and automatic 30-day link expiration.

**Live Demo:** https://deviant-423u.onrender.com/

## Key Features

- **Custom & Random Aliases:** Generate cryptographically secure 6-character codes (`secrets`) or define your own custom short slug with reserved-route protection.
- **30-Day TTL (Auto-Expiration):** Every shortened link lives for 30 days (`expires_at`). Expired links are automatically purged on access (`410 Gone`), freeing up their short codes.
- **Privacy-First Architecture:** No public global link feed and no unauthenticated deletion — users cannot view or break links created by others. Session history is stored locally on the client via `localStorage`.
- **On-the-Fly QR Codes:** Instant PNG QR code generation and download for every active short link (`/qr/{code}`).
- **Click Analytics:** Real-time click tracking and expiration countdown per short code (`/stats/{code}`).
- **Responsive UI:** Adaptive desktop table and mobile card layout with zero external CSS frameworks.

## Tech Stack

- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic
- **Database:** PostgreSQL 16 (`psycopg` v3)
- **Utilities:** `qrcode`, `Pillow`, `python-dotenv`
- **Frontend:** Vanilla HTML5, CSS3, JavaScript (`localStorage`, Fetch API)
- **Deployment:** Docker, Docker Compose, Render

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the web interface |
| `POST` | `/add` | Creates a short link with a 30-day TTL (`url`, optional `custom_code`) |
| `GET` | `/{code}` | Redirects to the original URL and increments the click counter |
| `GET` | `/stats/{code}` | Returns click count, original URL, and expiration timestamp |
| `GET` | `/qr/{code}` | Generates and streams a PNG QR code for the short URL |

## Local Setup (Docker)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/AminjonVakilov/deviant.git
   cd deviant