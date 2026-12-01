# AI-Based Virtual Try-On System

An academic Flask application for fashion browsing, rule-based virtual analysis, cart and order management, reviews, wardrobe, and a research storefront.

## Technology

- Python 3.12
- Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF
- SQLite locally; PostgreSQL for production
- Pillow, NumPy, OpenCV, scikit-learn
- Gunicorn for Linux production
- Vanilla HTML, CSS, and JavaScript

## Features

Phases 1–4 provide authentication and admin accounts, seeded products and sizes, storefront and search, wishlist, try-on analysis, wardrobe, rule-based assistant, cart, checkout, orders, reviews, and admin order management.

## Windows Setup

```powershell
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a unique `SECRET_KEY` and local settings in `.env`, then:

```powershell
flask seed
flask create-admin --name "Administrator" --email "admin@example.com"
python app.py
```

Open `http://127.0.0.1:5000`.

## Environment

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Required for sessions and CSRF |
| `DATABASE_URL` | SQLAlchemy URL; SQLite fallback is local only |
| `FLASK_ENV` | `development` or `production` |
| `UPLOAD_FOLDER` | Private upload storage directory |
| `MAX_CONTENT_LENGTH` | Maximum request size in bytes |
| `SESSION_COOKIE_SECURE` | `True` only when HTTPS is used |
| `SESSION_COOKIE_HTTPONLY` | Block JavaScript cookie access |
| `SESSION_COOKIE_SAMESITE` | Usually `Lax` |

Never commit `.env`. Use a strong random secret in production.

## Database

Local SQLite is stored at `instance/app.db`. Preserve the file and back it up before deployment:

```powershell
Copy-Item instance\app.db instance\app.db.backup
```

Migration commands:

```powershell
flask db migrate -m "Describe change"
flask db upgrade
flask db current
```

For production, back up the PostgreSQL database first, set `DATABASE_URL`, inspect migration SQL, and run `flask db upgrade` manually. The project has no destructive migration operations.

## Production Server

The WSGI entrypoint is `wsgi:app`:

```powershell
python -c "from wsgi import app; print(app.url_map)"
```

On Linux:

```bash
gunicorn wsgi:app --config gunicorn_config.py
```

Set `FLASK_ENV=production`, `SECRET_KEY`, `DATABASE_URL`, secure cookies, and persistent `UPLOAD_FOLDER` before startup.

## Render Deployment

1. Push the repository to GitHub.
2. Create a Render PostgreSQL database.
3. Create a Render web service from `render.yaml` or manual configuration.
4. Set `SECRET_KEY`, `FLASK_ENV=production`, and `DATABASE_URL`.
5. Set `UPLOAD_FOLDER=/var/data/uploads` and attach a persistent disk.
6. Build: `pip install -r requirements.txt`
7. Start: `gunicorn wsgi:app --config gunicorn_config.py`
8. Health check: `/api/health`
9. Back up PostgreSQL and run migrations manually after deployment.

Rendered configuration is prepared, but no account or public deployment is claimed.

## Railway or VPS

Use the same environment variables and WSGI command. On a VPS, place Gunicorn behind HTTPS (Nginx or Caddy), configure a persistent uploads volume, and set secure cookies. Railway must provide `DATABASE_URL` and a persistent volume for uploads.

## Upload Privacy

Try-on uploads are stored outside public static directories. Access is provided only through authenticated ownership-checked routes. Persistent platforms require a mounted volume at `UPLOAD_FOLDER`. Test uploads such as `test_person.jpg` and `test_clothing.jpg` must not be released.

## API Overview

- `GET /api/health`
- `GET /api/products`
- `GET /api/products/search`
- `POST /api/cart/add`
- `POST /api/cart/update`
- `POST /api/cart/remove`
- `GET /api/cart/count`
- `POST /tryon/analyze`
- `POST /assistant/recommend`
- `POST /reviews/add`
- `GET /api/reviews/<product_id>`

All mutation routes use CSRF protection. Login-protected resources enforce ownership.

## Security

Passwords use Werkzeug hashing; Flask-Login protects private routes; Flask-WTF provides CSRF protection; SQLAlchemy uses parameterized queries; templates use escaping; uploads are type/size/content validated; private uploads require ownership; and security headers are added in application responses.

## Limitations

The try-on is a local prototype using geometric/computer-vision heuristics, not generative AI. Online payment is simulated. PostgreSQL, persistent storage, TLS, and public deployment require manual platform configuration.
