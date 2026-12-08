from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
import secrets
import sqlite3
import sys
import time
import uuid
import unicodedata
from datetime import date, datetime, timezone
from functools import wraps
from getpass import getpass
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, g, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INSTANCE_DIR = PROJECT_ROOT / "instance"
DB_PATH = Path(os.environ.get("OPMEER_DATABASE", INSTANCE_DIR / "opmeer.sqlite3"))
SESSION_COOKIE = "opmeer_session"
CSRF_COOKIE = "opmeer_csrf"
SESSION_TTL_SECONDS = 8 * 60 * 60
CONTENT_TYPES = {
    "news": "Nieuws",
    "services": "Dienst",
    "projects": "Project",
    "pages": "Pagina",
}
CONTENT_STATUSES = {"draft", "published"}
SUBMISSION_STATUSES = {"received", "in_progress", "completed", "rejected"}
LOGIN_ATTEMPTS: dict[str, list[float]] = {}
SUBMISSION_ATTEMPTS: dict[str, list[float]] = {}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'editor')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    csrf_hash TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires_at);
CREATE TABLE IF NOT EXISTS content (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN ('news', 'services', 'projects', 'pages')),
    slug TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    keywords TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    target_group TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK (status IN ('draft', 'published')),
    published_at TEXT NOT NULL DEFAULT '',
    image_url TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(type, slug)
);
CREATE INDEX IF NOT EXISTS content_public ON content(type, status, published_at);
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN ('report', 'appointment')),
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL,
    requested_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK (status IN ('received', 'in_progress', 'completed', 'rejected')),
    privacy_accepted INTEGER NOT NULL CHECK (privacy_accepted = 1),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS submissions_status ON submissions(status, created_at);
"""

SEED_CONTENT = [
    {
        "type": "news",
        "slug": "burgemeestersbezoek",
        "title": "In een kleine gemeente is het leven een beetje grootser",
        "summary": "Burgemeester Herman Wiersema ontving een bezoek van de commissaris van de Koning.",
        "category": "Gemeente",
        "keywords": "burgemeester bezoek gemeente nieuws",
        "body": "Dit is een voorbeeldbericht voor de demonstratiewebsite.",
        "status": "published",
        "published_at": "2026-11-19",
    },
    {
        "type": "news",
        "slug": "openbare-verlichting",
        "title": "Storingen aan de openbare verlichting",
        "summary": "Lees waarom herstel soms langer duurt en hoe u een storing kunt melden.",
        "category": "Onderhoud",
        "keywords": "storing openbare verlichting melding onderhoud",
        "body": "Dit is een voorbeeldbericht voor de demonstratiewebsite.",
        "status": "published",
        "published_at": "2026-11-19",
    },
    {
        "type": "news",
        "slug": "energiebesparing",
        "title": "Energiebesparingsakkoord Noord-Holland",
        "summary": "Gemeenten werken samen aan een duurzamere provincie en de energietransitie.",
        "category": "Duurzaamheid",
        "keywords": "energie besparing duurzaamheid",
        "body": "Dit is een voorbeeldbericht voor de demonstratiewebsite.",
        "status": "published",
        "published_at": "2026-11-18",
    },
    {
        "type": "services",
        "slug": "verhuizen",
        "title": "Verhuizen",
        "summary": "Adres wijzigen, verhuizen en verhuisgegevens doorgeven.",
        "category": "Inwonerszaken",
        "keywords": "verhuizen verhuis adreswijziging",
        "body": "Geef uw adreswijziging op tijd door. Neem contact op met de gemeente voor de actuele werkwijze.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "services",
        "slug": "rijbewijs",
        "title": "Rijbewijs aanvragen of verlengen",
        "summary": "Lees wat u nodig heeft voor een aanvraag of verlenging.",
        "category": "Reisdocumenten",
        "keywords": "rijbewijs aanvragen verlengen",
        "body": "Neem voor een echte aanvraag contact op met het gemeentehuis.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "services",
        "slug": "reisdocumenten",
        "title": "Paspoort of identiteitskaart",
        "summary": "Bekijk de informatie over reisdocumenten.",
        "category": "Reisdocumenten",
        "keywords": "paspoort identiteitskaart reisdocument",
        "body": "Neem voor een echte aanvraag contact op met het gemeentehuis.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "services",
        "slug": "zorg-en-ondersteuning",
        "title": "Zorg, welzijn en geldzaken",
        "summary": "Informatie over hulp, ondersteuning en gemeentelijke regelingen.",
        "category": "Zorg en welzijn",
        "keywords": "zorg welzijn hulp geldzaken ondersteuning",
        "body": "Neem voor persoonlijke ondersteuning contact op met de gemeente.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "projects",
        "slug": "wonen-in-opmeer",
        "title": "Wonen in Opmeer",
        "summary": "Informatie over woningbouwplannen en wonen in de gemeente.",
        "category": "Wonen",
        "keywords": "wonen woningbouw bouwen",
        "body": "Dit project is een voorbeeld voor het CMS-prototype.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "projects",
        "slug": "duurzaam-opmeer",
        "title": "Duurzaam Opmeer",
        "summary": "Informatie over energie, groen wonen en verduurzaming.",
        "category": "Duurzaamheid",
        "keywords": "duurzaam energie groen isolatie",
        "body": "Dit project is een voorbeeld voor het CMS-prototype.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "pages",
        "slug": "werken-bij-gemeente-opmeer",
        "title": "Werken bij Gemeente Opmeer",
        "summary": "Bekijk informatie over werken bij en vacatures van de gemeente.",
        "category": "Organisatie",
        "keywords": "werken baan vacature gemeente",
        "body": "Dit is een voorbeeldpagina. Voeg actuele vacatures en informatie via het CMS toe.",
        "target_group": "Werkzoekenden",
        "status": "published",
    },
    {
        "type": "pages",
        "slug": "bekendmakingen",
        "title": "Bekendmakingen",
        "summary": "Officiële publicaties en bekendmakingen van de gemeente.",
        "category": "Publicaties",
        "keywords": "bekendmakingen publicaties vergunningen",
        "body": "Dit is een voorbeeldpagina. Publiceer actuele bekendmakingen via het CMS.",
        "target_group": "Inwoners",
        "status": "published",
    },
    {
        "type": "pages",
        "slug": "contact-opmeer",
        "title": "Contact",
        "summary": "Neem contact op met de gemeente of bekijk het bezoekadres.",
        "category": "Contact",
        "keywords": "contact telefoon e-mail adres gemeente",
        "body": "Telefoon: 0226 - 363 333. E-mail: gemeente@opmeer.nl. WhatsApp: 06 1602 7196. Bezoekadres: Klaproos 1, 1716 VS Opmeer. Postadres: Postbus 199, 1715 ZK Spanbroek.",
        "target_group": "Inwoners en ondernemers",
        "status": "published",
    },
]


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.update(
        DATABASE=str(DB_PATH),
        UPLOAD_DIRECTORY=str(PROJECT_ROOT / "uploads"),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024 + 128 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_SECURE=os.environ.get("OPMEER_COOKIE_SECURE") == "1",
    )
    if test_config:
        app.config.update(test_config)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
            "frame-ancestors 'none'"
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.name, message=error.description), error.code
        return error

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled request error", exc_info=error)
        if request.path.startswith("/api/"):
            return jsonify(error="Internal Server Error", message="De aanvraag kon niet worden verwerkt."), 500
        return "Er is een fout opgetreden.", 500

    def database() -> sqlite3.Connection:
        if "database" not in g:
            path = Path(app.config["DATABASE"])
            path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(path, timeout=10)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            g.database = connection
        return g.database

    @app.teardown_appcontext
    def close_database(_error=None):
        connection = g.pop("database", None)
        if connection is not None:
            connection.close()

    def seed_database(connection: sqlite3.Connection) -> None:
        connection.executescript(SCHEMA)
        if connection.execute("SELECT COUNT(*) FROM content").fetchone()[0] == 0:
            now = utc_now()
            connection.executemany(
                """INSERT INTO content
                   (type, slug, title, summary, category, keywords, body, target_group,
                    status, published_at, image_url, created_at, updated_at)
                   VALUES (:type, :slug, :title, :summary, :category, :keywords, :body,
                           :target_group, :status, :published_at, '', :now, :now)""",
                [
                    {
                        **item,
                        "target_group": item.get("target_group", ""),
                        "published_at": item.get("published_at", date.today().isoformat()),
                        "now": now,
                    }
                    for item in SEED_CONTENT
                ],
            )
        cutoff = datetime.fromtimestamp(
            time.time() - 30 * 24 * 60 * 60, timezone.utc
        ).isoformat(timespec="seconds")
        connection.execute("DELETE FROM submissions WHERE created_at < ?", (cutoff,))
        connection.commit()

    @app.before_request
    def ensure_schema():
        if request.path.startswith("/api/"):
            seed_database(database())

    def current_session():
        token = request.cookies.get(SESSION_COOKIE, "")
        if not re.fullmatch(r"[a-f0-9]{64}", token):
            return None
        return database().execute(
            """SELECT sessions.token_hash, sessions.csrf_hash, sessions.expires_at,
                      users.id, users.username, users.role
               FROM sessions JOIN users ON users.id = sessions.user_id
               WHERE sessions.token_hash = ? AND sessions.expires_at > ?""",
            (hash_token(token), int(time.time())),
        ).fetchone()

    def require_role(*roles):
        def decorator(function):
            @wraps(function)
            def wrapped(*args, **kwargs):
                user = current_session()
                if user is None:
                    return jsonify(error="Unauthorized", message="Log in om deze actie uit te voeren."), 401
                if roles and user["role"] not in roles:
                    return jsonify(error="Forbidden", message="U heeft geen rechten voor deze actie."), 403
                g.user = user
                return function(*args, **kwargs)

            return wrapped

        return decorator

    def check_csrf() -> None:
        cookie_token = request.cookies.get(CSRF_COOKIE, "")
        supplied_token = request.headers.get("X-CSRF-Token", "")
        if (
            not re.fullmatch(r"[a-f0-9]{64}", cookie_token)
            or not hmac.compare_digest(cookie_token, supplied_token)
        ):
            from werkzeug.exceptions import Forbidden

            raise Forbidden("De beveiligingscontrole is verlopen. Vernieuw de pagina en probeer opnieuw.")
        active_session = current_session()
        if active_session is not None and not hmac.compare_digest(
            active_session["csrf_hash"], hash_token(supplied_token)
        ):
            from werkzeug.exceptions import Forbidden

            raise Forbidden("De beveiligingscontrole is ongeldig. Vernieuw de pagina en probeer opnieuw.")

    def json_payload() -> dict:
        payload = request.get_json()
        if not isinstance(payload, dict):
            from werkzeug.exceptions import BadRequest

            raise BadRequest("Verstuur de gegevens als een JSON-object.")
        return payload

    def set_csrf_cookie(response, token: str):
        response.set_cookie(
            CSRF_COOKIE,
            token,
            httponly=True,
            secure=app.config["SESSION_COOKIE_SECURE"],
            samesite="Strict",
            path="/",
            max_age=SESSION_TTL_SECONDS,
        )
        return response

    def set_session_cookie(response, token: str):
        response.set_cookie(
            SESSION_COOKIE,
            token,
            httponly=True,
            secure=app.config["SESSION_COOKIE_SECURE"],
            samesite="Strict",
            path="/",
            max_age=SESSION_TTL_SECONDS,
        )
        return response

    def content_row(row: sqlite3.Row) -> dict:
        return {key: row[key] for key in row.keys()}

    def valid_resource(resource: str) -> bool:
        return resource in CONTENT_TYPES

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    @app.get("/api/session")
    def session_info():
        active = current_session()
        csrf = request.cookies.get(CSRF_COOKIE, "")
        if (
            active is None
            or not re.fullmatch(r"[a-f0-9]{64}", csrf)
            or not hmac.compare_digest(active["csrf_hash"], hash_token(csrf))
        ):
            csrf = secrets.token_hex(32)
            if active is not None:
                database().execute(
                    "UPDATE sessions SET csrf_hash = ? WHERE token_hash = ?",
                    (hash_token(csrf), active["token_hash"]),
                )
                database().commit()
        user = (
            {"id": active["id"], "username": active["username"], "role": active["role"]}
            if active is not None
            else None
        )
        return set_csrf_cookie(jsonify(csrfToken=csrf, user=user), csrf)

    @app.post("/api/login")
    def login():
        check_csrf()
        address = request.remote_addr or "unknown"
        now = time.time()
        attempts = [stamp for stamp in LOGIN_ATTEMPTS.get(address, []) if now - stamp < 900]
        if len(attempts) >= 5:
            return jsonify(error="Too Many Requests", message="Te veel pogingen. Probeer het over 15 minuten opnieuw."), 429
        payload = json_payload()
        username = clean_string(payload, "username", 80)
        password = payload.get("password")
        if not isinstance(password, str) or not 1 <= len(password) <= 256:
            password = ""
        user = database().execute(
            "SELECT id, username, password_hash, role FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            attempts.append(now)
            LOGIN_ATTEMPTS[address] = attempts
            return jsonify(error="Unauthorized", message="Gebruikersnaam of wachtwoord is onjuist."), 401

        LOGIN_ATTEMPTS.pop(address, None)
        database().execute("DELETE FROM sessions WHERE expires_at <= ?", (int(now),))
        token = secrets.token_hex(32)
        csrf = secrets.token_hex(32)
        database().execute(
            "INSERT INTO sessions (token_hash, csrf_hash, user_id, expires_at) VALUES (?, ?, ?, ?)",
            (hash_token(token), hash_token(csrf), user["id"], int(now) + SESSION_TTL_SECONDS),
        )
        database().commit()
        response = jsonify(
            user={"id": user["id"], "username": user["username"], "role": user["role"]},
            csrfToken=csrf,
        )
        set_session_cookie(response, token)
        return set_csrf_cookie(response, csrf)

    @app.post("/api/logout")
    def logout():
        check_csrf()
        active = current_session()
        if active is not None:
            database().execute("DELETE FROM sessions WHERE token_hash = ?", (active["token_hash"],))
            database().commit()
        response = jsonify(message="U bent uitgelogd.")
        response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="Strict")
        response.delete_cookie(CSRF_COOKIE, path="/", httponly=True, samesite="Strict")
        return response

    @app.get("/api/content/<resource>")
    def list_content(resource):
        if not valid_resource(resource):
            return jsonify(error="Not Found", message="Onbekend type content."), 404
        show_all = request.args.get("all") == "1"
        if show_all:
            user = current_session()
            if user is None:
                return jsonify(error="Unauthorized", message="Log in om concepten te bekijken."), 401
            rows = database().execute(
                "SELECT * FROM content WHERE type = ? ORDER BY updated_at DESC, id DESC",
                (resource,),
            ).fetchall()
        else:
            rows = database().execute(
                """SELECT * FROM content WHERE type = ? AND status = 'published'
                   ORDER BY published_at DESC, id DESC""",
                (resource,),
            ).fetchall()
        return jsonify(items=[content_row(row) for row in rows])

    @app.get("/api/content/by-slug/<slug>")
    def content_by_slug(slug):
        row = database().execute(
            "SELECT * FROM content WHERE slug = ? AND status = 'published'",
            (slug,),
        ).fetchone()
        if row is None:
            return jsonify(error="Not Found", message="Deze pagina bestaat niet."), 404
        return jsonify(item=content_row(row))

    @app.get("/api/search")
    def search_content():
        query = clean_string(request.args, "q", 160)
        terms = [term for term in re.split(r"\s+", query) if term]
        if not terms:
            return jsonify(items=[])
        predicates = " OR ".join(
            "(title LIKE ? ESCAPE '\\' OR summary LIKE ? ESCAPE '\\' "
            "OR keywords LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\' "
            "OR target_group LIKE ? ESCAPE '\\')"
            for _term in terms
        )
        parameters = tuple(
            f"%{escape_like(term)}%"
            for term in terms
            for _field in range(5)
        )
        rows = database().execute(
            f"SELECT * FROM content WHERE status = 'published' AND ({predicates})",
            parameters,
        ).fetchall()
        items = []
        for row in rows:
            searchable = " ".join(
                row[key] for key in ("title", "summary", "keywords", "category", "target_group")
            ).casefold()
            score = sum(term.casefold() in searchable for term in terms)
            items.append({**content_row(row), "score": score})
        items.sort(key=lambda item: (-item["score"], item["title"].casefold()))
        return jsonify(items=items)

    @app.post("/api/submissions")
    def create_submission():
        check_csrf()
        address = request.remote_addr or "unknown"
        now_epoch = time.time()
        recent = [stamp for stamp in SUBMISSION_ATTEMPTS.get(address, []) if now_epoch - stamp < 600]
        if len(recent) >= 10:
            return jsonify(error="Too Many Requests", message="U heeft te veel aanvragen verstuurd. Probeer het later opnieuw."), 429
        payload = json_payload()
        submission_type = payload.get("type")
        if submission_type not in {"report", "appointment"}:
            return jsonify(error="Bad Request", message="Kies een geldige soort aanvraag."), 400
        name = clean_string(payload, "name", 100)
        email = clean_string(payload, "email", 254)
        phone = clean_string(payload, "phone", 30)
        location = clean_string(payload, "location", 160)
        message = clean_string(payload, "message", 2000)
        requested_date = clean_string(payload, "requestedDate", 10)
        if len(name) < 2:
            return jsonify(error="Bad Request", message="Vul uw naam in."), 400
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return jsonify(error="Bad Request", message="Vul een geldig e-mailadres in."), 400
        if len(message) < 10:
            return jsonify(error="Bad Request", message="Geef een korte toelichting van minimaal 10 tekens."), 400
        if submission_type == "report" and len(location) < 3:
            return jsonify(error="Bad Request", message="Vul de locatie van de melding in."), 400
        if submission_type == "appointment":
            try:
                appointment_date = date.fromisoformat(requested_date)
            except ValueError:
                return jsonify(error="Bad Request", message="Kies een geldige gewenste afspraakdatum."), 400
            if appointment_date < date.today():
                return jsonify(error="Bad Request", message="De gewenste afspraakdatum mag niet in het verleden liggen."), 400
        if payload.get("privacyAccepted") is not True:
            return jsonify(error="Bad Request", message="Bevestig dat u de privacyverklaring heeft gelezen."), 400

        now = utc_now()
        database().execute(
            """INSERT INTO submissions
               (type, name, email, phone, location, message, requested_date, status,
                privacy_accepted, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'received', 1, ?, ?)""",
            (submission_type, name, email, phone, location, message, requested_date, now, now),
        )
        database().commit()
        recent.append(now_epoch)
        SUBMISSION_ATTEMPTS[address] = recent
        return jsonify(message="Uw aanvraag is ontvangen.", reference="OPM-" + secrets.token_hex(3).upper()), 201

    @app.get("/api/admin/submissions")
    @require_role("admin", "editor")
    def list_submissions():
        rows = database().execute(
            "SELECT * FROM submissions ORDER BY created_at DESC, id DESC"
        ).fetchall()
        return jsonify(items=[dict(row) for row in rows])

    @app.patch("/api/admin/submissions/<int:submission_id>")
    @require_role("admin", "editor")
    def update_submission(submission_id):
        check_csrf()
        payload = json_payload()
        status = payload.get("status")
        if status not in SUBMISSION_STATUSES:
            return jsonify(error="Bad Request", message="Kies een geldige afhandelstatus."), 400
        cursor = database().execute(
            "UPDATE submissions SET status = ?, updated_at = ? WHERE id = ?",
            (status, utc_now(), submission_id),
        )
        database().commit()
        if cursor.rowcount == 0:
            return jsonify(error="Not Found", message="Deze inzending bestaat niet."), 404
        return jsonify(message="De afhandelstatus is opgeslagen.")

    @app.delete("/api/admin/submissions/<int:submission_id>")
    @require_role("admin")
    def delete_submission(submission_id):
        check_csrf()
        cursor = database().execute("DELETE FROM submissions WHERE id = ?", (submission_id,))
        database().commit()
        if cursor.rowcount == 0:
            return jsonify(error="Not Found", message="Deze inzending bestaat niet."), 404
        return jsonify(message="De inzending is verwijderd.")

    @app.post("/api/admin/images")
    @require_role("admin", "editor")
    def upload_image():
        check_csrf()
        uploaded = request.files.get("image")
        if uploaded is None or not uploaded.filename:
            return jsonify(error="Bad Request", message="Selecteer eerst een afbeelding."), 400
        data = uploaded.read(2 * 1024 * 1024 + 1)
        if not data or len(data) > 2 * 1024 * 1024:
            return jsonify(error="Bad Request", message="Afbeeldingen mogen maximaal 2 MB groot zijn."), 400
        image_types = [
            ("image/jpeg", ".jpg", data.startswith(b"\xff\xd8\xff")),
            ("image/png", ".png", data.startswith(b"\x89PNG\r\n\x1a\n")),
            ("image/gif", ".gif", data.startswith((b"GIF87a", b"GIF89a"))),
            ("image/webp", ".webp", len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"),
        ]
        match = next(
            ((extension, mimetype) for mimetype, extension, valid in image_types if valid and uploaded.mimetype == mimetype),
            None,
        )
        if match is None:
            return jsonify(error="Unsupported Media Type", message="Gebruik een geldige JPG-, PNG-, GIF- of WebP-afbeelding."), 415
        extension, _mimetype = match
        upload_directory = Path(app.config["UPLOAD_DIRECTORY"])
        upload_directory.mkdir(exist_ok=True)
        filename = f"{uuid.uuid4().hex}{extension}"
        (upload_directory / filename).write_bytes(data)
        return jsonify(image_url=f"/uploads/{filename}"), 201

    @app.post("/api/content/<resource>")
    @require_role("admin", "editor")
    def create_content(resource):
        if not valid_resource(resource):
            return jsonify(error="Not Found", message="Onbekend type content."), 404
        check_csrf()
        data, error = validate_content(request.get_json(), resource)
        if error:
            return jsonify(error="Bad Request", message=error), 400
        now = utc_now()
        try:
            cursor = database().execute(
                """INSERT INTO content
                   (type, slug, title, summary, category, keywords, body, target_group,
                    status, published_at, image_url, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    resource,
                    data["slug"],
                    data["title"],
                    data["summary"],
                    data["category"],
                    data["keywords"],
                    data["body"],
                    data["target_group"],
                    data["status"],
                    data["published_at"],
                    data["image_url"],
                    now,
                    now,
                ),
            )
        except sqlite3.IntegrityError:
            return jsonify(error="Conflict", message="Er bestaat al content met deze paginanaam."), 409
        database().commit()
        return jsonify(item=content_row(database().execute(
            "SELECT * FROM content WHERE id = ?", (cursor.lastrowid,)
        ).fetchone())), 201

    @app.put("/api/content/<resource>/<int:content_id>")
    @require_role("admin", "editor")
    def edit_content(resource, content_id):
        if not valid_resource(resource):
            return jsonify(error="Not Found", message="Onbekend type content."), 404
        check_csrf()
        data, error = validate_content(request.get_json(), resource)
        if error:
            return jsonify(error="Bad Request", message=error), 400
        try:
            cursor = database().execute(
                """UPDATE content SET slug = ?, title = ?, summary = ?, category = ?,
                   keywords = ?, body = ?, target_group = ?, status = ?, published_at = ?,
                   image_url = ?, updated_at = ? WHERE id = ? AND type = ?""",
                (
                    data["slug"],
                    data["title"],
                    data["summary"],
                    data["category"],
                    data["keywords"],
                    data["body"],
                    data["target_group"],
                    data["status"],
                    data["published_at"],
                    data["image_url"],
                    utc_now(),
                    content_id,
                    resource,
                ),
            )
        except sqlite3.IntegrityError:
            return jsonify(error="Conflict", message="Er bestaat al content met deze paginanaam."), 409
        if cursor.rowcount == 0:
            return jsonify(error="Not Found", message="Deze content bestaat niet."), 404
        database().commit()
        return jsonify(message="De content is gewijzigd.")

    @app.delete("/api/content/<resource>/<int:content_id>")
    @require_role("admin", "editor")
    def remove_content(resource, content_id):
        if not valid_resource(resource):
            return jsonify(error="Not Found", message="Onbekend type content."), 404
        check_csrf()
        cursor = database().execute(
            "DELETE FROM content WHERE id = ? AND type = ?",
            (content_id, resource),
        )
        database().commit()
        if cursor.rowcount == 0:
            return jsonify(error="Not Found", message="Deze content bestaat niet."), 404
        return jsonify(message="De content is verwijderd.")

    @app.get("/")
    @app.get("/index.html")
    def homepage():
        return send_from_directory(PROJECT_ROOT, "index.html")

    @app.get("/<path:asset_path>")
    def static_asset(asset_path):
        allowed_roots = {"assets", "css", "data", "js", "pages", "uploads"}
        first_part = Path(asset_path).parts[0] if Path(asset_path).parts else ""
        if first_part not in allowed_roots:
            from werkzeug.exceptions import NotFound

            raise NotFound()
        if first_part == "uploads":
            relative_path = Path(asset_path).as_posix().partition("/")[2]
            return send_from_directory(app.config["UPLOAD_DIRECTORY"], relative_path)
        return send_from_directory(PROJECT_ROOT, asset_path)

    return app


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def clean_string(payload, key: str, maximum: int) -> str:
    value = payload.get(key, "")
    if not isinstance(value, str):
        return ""
    return value.strip()[:maximum]


def escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", ascii_value)).strip("-")


def validate_content(payload, resource: str) -> tuple[dict, str | None]:
    if not isinstance(payload, dict):
        return {}, "Vul de velden in met geldige tekst."
    title = clean_string(payload, "title", 120)
    summary = clean_string(payload, "summary", 500)
    slug = slugify(clean_string(payload, "slug", 120) or title)
    status = payload.get("status")
    if len(title) < 3 or len(summary) < 5 or not slug:
        return {}, "Titel, paginanaam en samenvatting zijn verplicht."
    if status not in CONTENT_STATUSES:
        return {}, "Kies concept of gepubliceerd."
    published_at = clean_string(payload, "published_at", 10)
    if not published_at:
        published_at = date.today().isoformat()
    try:
        date.fromisoformat(published_at)
    except ValueError:
        return {}, "Vul een geldige publicatiedatum in."
    image_url = clean_string(payload, "image_url", 500)
    if image_url:
        parsed = urlparse(image_url)
        if not (image_url.startswith("/assets/") or image_url.startswith("/uploads/")):
            return {}, "Afbeeldingen moeten verwijzen naar een lokaal pad onder /assets/ of /uploads/."
        if parsed.scheme or parsed.netloc or ".." in Path(image_url).parts:
            return {}, "Dit afbeeldingspad is niet toegestaan."
    return (
        {
            "slug": slug,
            "title": title,
            "summary": summary,
            "category": clean_string(payload, "category", 80),
            "keywords": clean_string(payload, "keywords", 500),
            "body": clean_string(payload, "body", 10000),
            "target_group": clean_string(payload, "target_group", 100),
            "status": status,
            "published_at": published_at,
            "image_url": image_url,
            "type_label": CONTENT_TYPES[resource],
        },
        None,
    )


def init_db(path: Path | str = DB_PATH) -> None:
    database_path = Path(path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.executescript(SCHEMA)
        if connection.execute("SELECT COUNT(*) FROM content").fetchone()[0] == 0:
            now = utc_now()
            connection.executemany(
                """INSERT INTO content
                   (type, slug, title, summary, category, keywords, body, target_group,
                    status, published_at, image_url, created_at, updated_at)
                   VALUES (:type, :slug, :title, :summary, :category, :keywords, :body,
                           :target_group, :status, :published_at, '', :now, :now)""",
                [
                    {
                        **item,
                        "target_group": item.get("target_group", ""),
                        "published_at": item.get("published_at", date.today().isoformat()),
                        "now": now,
                    }
                    for item in SEED_CONTENT
                ],
            )
        connection.commit()
    finally:
        connection.close()


def create_user(username: str, password: str, role: str = "editor", path: Path | str = DB_PATH) -> None:
    normalized_username = username.strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,80}", normalized_username):
        raise ValueError("Gebruikersnaam moet 3-80 letters, cijfers, punten, streepjes of underscores bevatten.")
    if len(password) < 12:
        raise ValueError("Gebruik een wachtwoord van minimaal 12 tekens.")
    if role not in {"admin", "editor"}:
        raise ValueError("Rol moet admin of editor zijn.")
    init_db(path)
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (normalized_username, generate_password_hash(password, method="scrypt"), role, utc_now()),
        )
        connection.commit()
    except sqlite3.IntegrityError as error:
        raise ValueError("Deze gebruikersnaam bestaat al.") from error
    finally:
        connection.close()


app = create_app()


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "init-db":
        init_db()
        print(f"Database klaar: {DB_PATH}")
        return
    if command == "create-user":
        if len(sys.argv) < 3:
            raise SystemExit("Gebruik: python backend/app.py create-user <gebruikersnaam> [admin|editor]")
        username = sys.argv[2]
        role = sys.argv[3] if len(sys.argv) > 3 else "editor"
        password = getpass("Nieuw wachtwoord (minimaal 12 tekens): ")
        confirmation = getpass("Herhaal het wachtwoord: ")
        if password != confirmation:
            raise SystemExit("De wachtwoorden komen niet overeen.")
        create_user(username, password, role)
        print(f"Gebruiker {username} aangemaakt met rol {role}.")
        return
    init_db()
    app.run(
        host=os.environ.get("OPMEER_HOST", "127.0.0.1"),
        port=int(os.environ.get("OPMEER_PORT", "5000")),
        debug=False,
    )


if __name__ == "__main__":
    main()
