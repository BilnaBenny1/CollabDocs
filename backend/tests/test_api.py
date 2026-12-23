from io import BytesIO

import pytest
from docx import Document as WordDocument
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import load_secret_key
from app import main as app_main
from app.database import Base


def make_text_pdf(text):
    stream = f"BT /F1 12 Tf 72 72 Td ({text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def test_local_jwt_secret_persists_across_loads(tmp_path, monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    secret_file = tmp_path / ".local_jwt_secret"

    first_secret = load_secret_key(secret_file)
    second_secret = load_secret_key(secret_file)

    assert len(first_secret) >= 48
    assert second_secret == first_secret


def test_production_requires_configured_jwt_secret(tmp_path, monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.setenv("APP_ENV", "production")

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY must be configured in production"):
        load_secret_key(tmp_path / ".local_jwt_secret")


def test_health_checks_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("app_env", ["development", "production"])
def test_demo_passwords_required_before_seeding(tmp_path, monkeypatch, app_env):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(app_main, "engine", test_engine)
    monkeypatch.setattr(app_main, "SessionLocal", sessionmaker(bind=test_engine))
    monkeypatch.setenv("APP_ENV", app_env)
    monkeypatch.delenv("BILNA_DEMO_PASSWORD", raising=False)
    monkeypatch.delenv("ANJALI_DEMO_PASSWORD", raising=False)

    try:
        with pytest.raises(
            RuntimeError,
            match="BILNA_DEMO_PASSWORD must be configured before seeding demo users",
        ):
            app_main.initialize_database()
    finally:
        test_engine.dispose()


def test_login_and_current_user(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "bilna@example.com", "password": "test-only-bilna-password"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    current = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert current.status_code == 200
    assert current.json()["email"] == "bilna@example.com"

    rejected = client.post(
        "/api/auth/login",
        json={"email": "bilna@example.com", "password": "incorrect"},
    )
    assert rejected.status_code == 401


@pytest.mark.parametrize(
    ("role", "email", "other_email"),
    [
        ("owner", "bilna@example.com", "anjali@example.com"),
        ("collaborator", "anjali@example.com", "bilna@example.com"),
    ],
)
def test_demo_login_tickets_authenticate_only_the_selected_account(client, role, email, other_email):
    ticket_response = client.post("/api/auth/demo-ticket", json={"role": role})
    assert ticket_response.status_code == 200
    ticket = ticket_response.json()["ticket"]
    assert len(ticket) <= 128
    assert "password" not in ticket_response.json()

    login = client.post("/api/auth/login", json={"email": email, "password": ticket})
    assert login.status_code == 200
    current = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert current.status_code == 200
    assert current.json()["email"] == email

    wrong_account = client.post(
        "/api/auth/login",
        json={"email": other_email, "password": ticket},
    )
    assert wrong_account.status_code == 401


def test_create_retrieve_update_document(client, bilna_headers):
    created = client.post("/api/documents", headers=bilna_headers, json={})
    assert created.status_code == 201
    document = created.json()
    assert document["title"] == "Untitled Document"
    assert document["permission"] == "owner"

    retrieved = client.get(f"/api/documents/{document['id']}", headers=bilna_headers)
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == document["id"]

    content = {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Saved"}]}]}
    updated = client.patch(
        f"/api/documents/{document['id']}",
        headers=bilna_headers,
        json={"title": "Project notes", "content": content},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Project notes"
    assert updated.json()["content"] == content


def test_delete_document_is_owner_only(client, bilna_headers):
    created = client.post("/api/documents", headers=bilna_headers, json={}).json()
    document_id = created["id"]
    anjali_login = client.post(
        "/api/auth/login",
        json={"email": "anjali@example.com", "password": "test-only-anjali-password"},
    ).json()
    anjali_headers = {"Authorization": f"Bearer {anjali_login['access_token']}"}

    denied = client.delete(f"/api/documents/{document_id}", headers=anjali_headers)
    assert denied.status_code == 404
    assert client.get(f"/api/documents/{document_id}", headers=bilna_headers).status_code == 200

    deleted = client.delete(f"/api/documents/{document_id}", headers=bilna_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/documents/{document_id}", headers=bilna_headers).status_code == 404


def test_requires_authentication_and_hides_private_documents(client, bilna_headers):
    created = client.post("/api/documents", headers=bilna_headers, json={}).json()
    assert client.get("/api/documents").status_code == 401
    anjali_login = client.post(
        "/api/auth/login",
        json={"email": "anjali@example.com", "password": "test-only-anjali-password"},
    ).json()
    anjali_headers = {"Authorization": f"Bearer {anjali_login['access_token']}"}
    response = client.get(f"/api/documents/{created['id']}", headers=anjali_headers)
    assert response.status_code == 404


def test_sharing_permissions(client, bilna_headers):
    created = client.post("/api/documents", headers=bilna_headers, json={}).json()
    document_id = created["id"]
    shared = client.post(
        f"/api/documents/{document_id}/shares",
        headers=bilna_headers,
        json={"email": "anjali@example.com", "permission": "viewer"},
    )
    assert shared.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": "anjali@example.com", "password": "test-only-anjali-password"},
    ).json()
    anjali_headers = {"Authorization": f"Bearer {login['access_token']}"}
    shared_documents = client.get("/api/documents/shared", headers=anjali_headers)
    assert shared_documents.status_code == 200
    assert shared_documents.json()[0]["id"] == document_id
    assert client.get(f"/api/documents/{document_id}", headers=anjali_headers).status_code == 200
    denied = client.patch(
        f"/api/documents/{document_id}",
        headers=anjali_headers,
        json={"content": {"type": "doc", "content": []}},
    )
    assert denied.status_code == 403

    changed = client.post(
        f"/api/documents/{document_id}/shares",
        headers=bilna_headers,
        json={"email": "anjali@example.com", "permission": "editor"},
    )
    assert changed.status_code == 201
    edited = client.patch(
        f"/api/documents/{document_id}",
        headers=anjali_headers,
        json={"content": {"type": "doc", "content": [{"type": "paragraph"}]}},
    )
    assert edited.status_code == 200
    assert edited.json()["permission"] == "editor"

    revoked = client.delete(f"/api/documents/{document_id}/shares/{shared.json()['user_id']}", headers=bilna_headers)
    assert revoked.status_code == 204
    assert client.get(f"/api/documents/{document_id}", headers=anjali_headers).status_code == 404


def test_upload_rejects_files_over_two_megabytes(client, bilna_headers):
    oversized = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={"file": ("large.txt", b"a" * (2 * 1024 * 1024 + 1), "text/plain")},
    )
    assert oversized.status_code == 413


def test_upload_text_and_validate_file(client, bilna_headers):
    uploaded = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={"file": ("meeting-notes.md", b"# Meeting\nNext steps", "text/markdown")},
    )
    assert uploaded.status_code == 201
    result = uploaded.json()
    assert result["title"] == "meeting-notes"
    assert result["content"]["content"][0]["content"][0]["text"] == "# Meeting"

    invalid = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={"file": ("image.png", b"not text", "image/png")},
    )
    assert invalid.status_code == 415


def test_upload_word_document_extracts_paragraphs_and_tables(client, bilna_headers):
    source = WordDocument()
    source.add_paragraph("Word document text")
    table = source.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "First cell"
    table.cell(0, 1).text = "Second cell"
    file_data = BytesIO()
    source.save(file_data)

    response = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={
            "file": (
                "meeting-notes.docx",
                file_data.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 201
    paragraphs = response.json()["content"]["content"]
    assert paragraphs[0]["content"][0]["text"] == "Word document text"
    assert paragraphs[1]["content"][0]["text"] == "First cell\tSecond cell"


def test_upload_pdf_extracts_text_and_rejects_scanned_or_invalid_pdfs(client, bilna_headers):
    response = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={"file": ("report.pdf", make_text_pdf("PDF report text"), "application/pdf")},
    )
    assert response.status_code == 201
    assert response.json()["content"]["content"][0]["content"][0]["text"] == "PDF report text"

    scanned = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={"file": ("scanned.pdf", make_text_pdf(""), "application/pdf")},
    )
    assert scanned.status_code == 422

    invalid = client.post(
        "/api/documents/upload",
        headers=bilna_headers,
        files={"file": ("broken.pdf", b"not a pdf", "application/pdf")},
    )
    assert invalid.status_code == 422
