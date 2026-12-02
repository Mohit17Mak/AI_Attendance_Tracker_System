import pytest

from app import create_app, db
from app.config import Config
from app.models import Attendance, Performance, Student, User


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ECHO = False
    WTF_CSRF_ENABLED = False
    GEMINI_API_KEY = None


@pytest.fixture()
def app_ctx():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        admin = User(username="admin", is_admin=True)
        admin.set_password("secret123")
        db.session.add(admin)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app_ctx):
    return app_ctx.test_client()


def test_health_and_auth_redirect(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "healthy"

    # Unauthenticated write route access should redirect to login
    resp = client.get("/students/add")
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_login_and_dashboard_access(client):
    resp = client.post(
        "/auth/login",
        data={"username": "admin", "password": "secret123"},
        follow_redirects=False,
    )
    assert resp.status_code == 302

    dash = client.get("/dashboard")
    assert dash.status_code == 200


def test_models_attendance_and_performance(app_ctx):
    student = Student(roll_no="CS2026", name="Mohit", semester=6)
    db.session.add(student)
    db.session.flush()

    att = Attendance(student_id=student.id, total_lectures=20, attended_lectures=14)
    perf = Performance(student_id=student.id, subject_name="Algorithms", marks=84.0)
    db.session.add_all([att, perf])
    db.session.commit()

    assert att.attendance_percentage == 70.0
    assert att.has_shortage is True
    assert perf.remark == "Good"
    assert student.average_marks == 84.0
