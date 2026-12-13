from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from posts.models import Category

CATS = "/api/v1/posts/cats/"


class CategoryPartialUpdateTests(APITestCase):
    def setUp(self):
        self.cat = Category.objects.create(title="Electronics")
        self.superuser = User.objects.create_superuser(
            username="root", email="root@example.com", password="pw"
        )
        self.user = User.objects.create_user(
            username="bob", email="bob@example.com", password="pw"
        )

    def report(self, label, r, extra=None):
        try:
            body = r.json()
        except Exception:
            body = getattr(r, "content", b"")[:200]
        suffix = f" extra={extra}" if extra is not None else ""
        print(f"[{label}] status={r.status_code} body={body}{suffix}")
        return r

    def test_patch_valid_title(self):
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser valid",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": "Gadgets"}, format="json"),
        )
        self.assertEqual(r.status_code, 200)
        self.cat.refresh_from_db()
        print(">>> persisted title:", self.cat.title)
        self.assertEqual(self.cat.title, "Gadgets")

    def test_patch_empty_body(self):
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser empty body",
            self.client.patch(f"{CATS}{self.cat.id}/", {}, format="json"),
        )
        self.cat.refresh_from_db()
        print(">>> title after empty PATCH:", self.cat.title)

    def test_patch_partial_only_updates_sent_field(self):
        # Category only has title, so add a second category and confirm no cross-talk.
        other = Category.objects.create(title="Books")
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser only one field",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": "Gadgets"}, format="json"),
        )
        other.refresh_from_db()
        self.cat.refresh_from_db()
        print(">>> target:", self.cat.title, "| other:", other.title)

    def test_patch_blank_title(self):
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser blank title",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": ""}, format="json"),
        )
        self.cat.refresh_from_db()
        print(">>> title after blank PATCH:", self.cat.title)

    def test_patch_title_too_long(self):
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser 101 chars",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": "x" * 101}, format="json"),
        )

    def test_patch_duplicate_title(self):
        Category.objects.create(title="Books")
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser duplicate title",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": "Books"}, format="json"),
        )
        print(">>> duplicate accepted:", r.status_code == 200)

    def test_patch_id_field_ignored(self):
        self.client.force_authenticate(self.superuser)
        r = self.report(
            "PATCH superuser id+title",
            self.client.patch(
                f"{CATS}{self.cat.id}/", {"id": 9999, "title": "Gadgets"}, format="json"
            ),
        )
        self.cat.refresh_from_db()
        print(">>> id after PATCH:", self.cat.id)

    def test_patch_unknown_field(self):
        self.client.force_authenticate(self.superuser)
        self.report(
            "PATCH superuser unknown field",
            self.client.patch(
                f"{CATS}{self.cat.id}/", {"nope": "x", "title": "Gadgets"}, format="json"
            ),
        )

    def test_patch_wrong_type(self):
        self.client.force_authenticate(self.superuser)
        self.report(
            "PATCH superuser int title",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": 123}, format="json"),
        )
        self.cat.refresh_from_db()
        print(">>> title after int PATCH:", repr(self.cat.title))

    def test_patch_anonymous(self):
        r = self.report(
            "PATCH anonymous",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": "Gadgets"}, format="json"),
        )
        self.cat.refresh_from_db()
        print(">>> title after anon PATCH:", self.cat.title)
        self.assertIn(r.status_code, (401, 403))

    def test_patch_normal_user(self):
        self.client.force_authenticate(self.user)
        r = self.report(
            "PATCH normal user",
            self.client.patch(f"{CATS}{self.cat.id}/", {"title": "Gadgets"}, format="json"),
        )
        self.cat.refresh_from_db()
        print(">>> title after normal-user PATCH:", self.cat.title)
        self.assertEqual(r.status_code, 403)

    def test_patch_missing_object(self):
        self.client.force_authenticate(self.superuser)
        self.report(
            "PATCH superuser missing id",
            self.client.patch(f"{CATS}999999/", {"title": "Gadgets"}, format="json"),
        )

    def test_patch_non_numeric_id(self):
        self.client.force_authenticate(self.superuser)
        self.report(
            "PATCH superuser non-numeric id",
            self.client.patch(f"{CATS}abc/", {"title": "Gadgets"}, format="json"),
        )

    def test_patch_trailing_slash_absent(self):
        self.client.force_authenticate(self.superuser)
        self.report(
            "PATCH superuser no trailing slash",
            self.client.patch(f"{CATS}{self.cat.id}", {"title": "Gadgets"}, format="json"),
        )
