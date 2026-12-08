from io import BytesIO
import tempfile
import unittest
from pathlib import Path

from backend.app import app, create_user, init_db


class BackendApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "test.sqlite3"
        upload_directory = Path(self.temporary_directory.name) / "uploads"
        app.config.update(
            TESTING=True,
            DATABASE=str(self.database_path),
            UPLOAD_DIRECTORY=str(upload_directory),
        )
        init_db(self.database_path)
        create_user("test-admin", "correct-horse-battery-29", "admin", self.database_path)
        self.client = app.test_client()
        self.csrf = self.client.get("/api/session").get_json()["csrfToken"]

    def tearDown(self):
        self.temporary_directory.cleanup()

    def headers(self):
        return {"X-CSRF-Token": self.csrf}

    def login(self):
        response = self.client.post(
            "/api/login",
            json={"username": "test-admin", "password": "correct-horse-battery-29"},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 200)
        self.csrf = response.get_json()["csrfToken"]

    def test_public_news_only_returns_published_content(self):
        for resource in ("news", "services", "projects", "pages"):
            with self.subTest(resource=resource):
                response = self.client.get(f"/api/content/{resource}")
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.get_json()["items"])
                self.assertTrue(all(item["status"] == "published" for item in response.get_json()["items"]))

    def test_cms_requires_login_and_csrf_for_content_changes(self):
        payload = {
            "title": "Concept nieuwsbericht",
            "summary": "Een voldoende lange samenvatting.",
            "status": "draft",
        }
        denied = self.client.post("/api/content/news", json=payload, headers=self.headers())
        self.assertEqual(denied.status_code, 401)

        self.login()
        created = self.client.post("/api/content/news", json=payload, headers=self.headers())
        self.assertEqual(created.status_code, 201)
        item = created.get_json()["item"]
        self.assertEqual(item["slug"], "concept-nieuwsbericht")
        self.assertEqual(item["status"], "draft")

        public_items = self.client.get("/api/content/news").get_json()["items"]
        self.assertNotIn(item["id"], [entry["id"] for entry in public_items])

    def test_csrf_is_required_for_writes(self):
        self.login()
        response = self.client.post(
            "/api/content/services",
            json={"title": "Nieuwe dienst", "summary": "Een korte omschrijving", "status": "published"},
        )
        self.assertEqual(response.status_code, 403)

    def test_bad_json_and_invalid_content_are_rejected(self):
        self.login()
        malformed = self.client.post(
            "/api/content/news",
            data="[]",
            content_type="application/json",
            headers=self.headers(),
        )
        self.assertEqual(malformed.status_code, 400)
        invalid = self.client.post(
            "/api/content/news",
            json={"title": "X", "summary": "kort", "status": "published"},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 400)

    def test_search_supports_multiple_terms_and_escapes_wildcards(self):
        response = self.client.get("/api/search?q=rijbewijs%20aanvragen")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(item["slug"] == "rijbewijs" for item in response.get_json()["items"]))
        wildcard = self.client.get("/api/search?q=%25")
        self.assertEqual(wildcard.status_code, 200)
        self.assertEqual(wildcard.get_json()["items"], [])

    def test_submission_requires_consent_and_can_be_processed(self):
        payload = {
            "type": "report",
            "name": "Test inwoner",
            "email": "test@example.com",
            "location": "Voorbeeldstraat 1",
            "message": "Een testmelding met voldoende toelichting.",
            "privacyAccepted": False,
        }
        rejected = self.client.post("/api/submissions", json=payload, headers=self.headers())
        self.assertEqual(rejected.status_code, 400)

        payload["privacyAccepted"] = True
        accepted = self.client.post("/api/submissions", json=payload, headers=self.headers())
        self.assertEqual(accepted.status_code, 201)

        self.login()
        submissions = self.client.get("/api/admin/submissions").get_json()["items"]
        self.assertEqual(len(submissions), 1)
        status_response = self.client.patch(
            f"/api/admin/submissions/{submissions[0]['id']}",
            json={"status": "in_progress"},
            headers=self.headers(),
        )
        self.assertEqual(status_response.status_code, 200)

    def test_image_upload_checks_file_signature_and_serves_local_image(self):
        self.login()
        invalid = self.client.post(
            "/api/admin/images",
            data={"image": (BytesIO(b"<svg></svg>"), "image.svg", "image/svg+xml")},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 415)

        valid = self.client.post(
            "/api/admin/images",
            data={"image": (BytesIO(b"\x89PNG\r\n\x1a\nexample"), "image.png", "image/png")},
            headers=self.headers(),
        )
        self.assertEqual(valid.status_code, 201)
        image_path = valid.get_json()["image_url"]
        response = self.client.get(image_path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        response.close()

    def test_public_pages_and_security_headers_are_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Gemeente Opmeer", response.data)
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        response.close()
        asset = self.client.get("/assets/opmeer-logo.svg")
        self.assertEqual(asset.status_code, 200)
        asset.close()
        for path in (
            "/pages/login.html",
            "/pages/cms.html",
            "/pages/aanvragen.html",
            "/pages/search.html",
            "/pages/detail.html",
            "/js/api.js",
            "/js/cms.js",
            "/js/aanvragen.js",
        ):
            with self.subTest(path=path):
                page = self.client.get(path)
                self.assertEqual(page.status_code, 200)
                page.close()


if __name__ == "__main__":
    unittest.main()
