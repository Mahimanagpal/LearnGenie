"""Tests for the shared PDF resource library: a separate database (stood
in here by a second in-memory SQLite DB, see conftest.py) plus local-disk
file storage (a throwaway temp directory, never your real library_storage/).
"""
import io

import app.routes.library as library_module


def _auth(client, email):
    client.post("/api/auth/register", json={"name": "Lib User", "email": email, "password": "secret123"})
    token = client.post("/api/auth/login", json={"email": email, "password": "secret123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _pdf_bytes(size=1024):
    # Minimal content; only the extension/content-type are checked, not real PDF structure.
    return b"%PDF-1.4\n" + (b"0" * size)


def test_upload_requires_auth(client):
    files = {"file": ("notes.pdf", io.BytesIO(_pdf_bytes()), "application/pdf")}
    resp = client.post("/api/library/upload", files=files, data={"title": "Notes"})
    assert resp.status_code == 401


def test_upload_rejects_non_pdf(client):
    headers = _auth(client, "upload1@example.com")
    files = {"file": ("notes.txt", io.BytesIO(b"plain text"), "text/plain")}
    resp = client.post("/api/library/upload", headers=headers, files=files, data={"title": "Notes"})
    assert resp.status_code == 400


def test_upload_list_download_roundtrip(client):
    headers = _auth(client, "upload2@example.com")
    files = {"file": ("python-notes.pdf", io.BytesIO(_pdf_bytes()), "application/pdf")}
    resp = client.post("/api/library/upload", headers=headers, files=files,
                        data={"title": "Python Notes", "skill": "Python", "description": "Handy cheat sheet"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["title"] == "Python Notes"
    assert body["size_bytes"] > 0
    assert body["uploaded_by_name"] == "Lib User"
    resource_id = body["id"]

    listed = client.get("/api/library", params={"skill": "Python"}).json()
    assert any(r["id"] == resource_id for r in listed)

    dl = client.get(f"/api/library/{resource_id}/download")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content.startswith(b"%PDF")

    # download_count should have incremented
    listed_again = client.get("/api/library", params={"skill": "Python"}).json()
    row = next(r for r in listed_again if r["id"] == resource_id)
    assert row["download_count"] == 1


def test_upload_rejects_file_over_size_limit(client, monkeypatch):
    import os

    headers = _auth(client, "upload3@example.com")
    # Shrink the limit for this test instead of actually uploading 500MB.
    monkeypatch.setattr(library_module, "MAX_UPLOAD_BYTES", 10)
    before = set(os.listdir(library_module.STORAGE_DIR))

    files = {"file": ("big.pdf", io.BytesIO(_pdf_bytes(size=1000)), "application/pdf")}
    resp = client.post("/api/library/upload", headers=headers, files=files, data={"title": "Too Big"})

    assert resp.status_code == 413
    # The partial file must be cleaned up, not left behind on disk.
    after = set(os.listdir(library_module.STORAGE_DIR))
    assert after == before


def test_only_uploader_or_admin_can_delete(client, db_session):
    uploader_headers = _auth(client, "owner@example.com")
    files = {"file": ("mine.pdf", io.BytesIO(_pdf_bytes()), "application/pdf")}
    resource_id = client.post("/api/library/upload", headers=uploader_headers, files=files,
                               data={"title": "Mine"}).json()["id"]

    other_headers = _auth(client, "intruder@example.com")
    resp = client.delete(f"/api/library/{resource_id}", headers=other_headers)
    assert resp.status_code == 403

    resp = client.delete(f"/api/library/{resource_id}", headers=uploader_headers)
    assert resp.status_code == 200

    resp = client.get(f"/api/library/{resource_id}/download")
    assert resp.status_code == 404


def test_admin_can_delete_anyones_upload(client, db_session):
    from app.models.models import User

    uploader_headers = _auth(client, "author@example.com")
    files = {"file": ("doc.pdf", io.BytesIO(_pdf_bytes()), "application/pdf")}
    resource_id = client.post("/api/library/upload", headers=uploader_headers, files=files,
                               data={"title": "Doc"}).json()["id"]

    admin_headers = _auth(client, "libadmin@example.com")
    db_session.query(User).filter(User.email == "libadmin@example.com").update({"role": "admin"})
    db_session.commit()

    resp = client.delete(f"/api/library/{resource_id}", headers=admin_headers)
    assert resp.status_code == 200
