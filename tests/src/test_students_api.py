from flask import Flask

from codeforces.src.database.data_classes import Student, StudentFields
from codeforces.src.views import api


def create_client(monkeypatch, students=(), known_dl_ids=()):
    class FakeDbClient:
        def __init__(self):
            self.students = list(students)

        def has_student_with_dl_id(self, dl_id):
            return dl_id in known_dl_ids

    monkeypatch.setattr(api, "db_client", FakeDbClient())
    app = Flask(__name__)
    app.register_blueprint(api.bp)
    return app.test_client()


def test_students_exists_returns_true_for_known_dl_id(monkeypatch):
    client = create_client(monkeypatch, known_dl_ids={"123456"})

    response = client.get("/codeforces/api/students/exists?DL_ID=123456")

    assert response.status_code == 200
    assert response.get_json() is True


def test_students_exists_returns_false_for_unknown_dl_id(monkeypatch):
    client = create_client(monkeypatch, known_dl_ids={"123456"})

    response = client.get("/codeforces/api/students/exists?DL_ID=654321")

    assert response.status_code == 200
    assert response.get_json() is False


def test_students_exists_rejects_invalid_dl_id(monkeypatch):
    client = create_client(monkeypatch)

    response = client.get("/codeforces/api/students/exists?DL_ID=12345")

    assert response.status_code == 400
    assert response.get_json() == {"error": "DL_ID must contain exactly 6 digits"}


def test_students_exists_accepts_path_parameter(monkeypatch):
    client = create_client(monkeypatch, known_dl_ids={"123456"})

    response = client.get("/codeforces/api/students/123456")

    assert response.status_code == 200
    assert response.get_json() is True


def test_students_list_contains_dl_id(monkeypatch):
    student = type("StudentStub", (), {"dict": lambda self: {"dl_id": "123456"}})()
    client = create_client(monkeypatch, students=[student])

    response = client.get("/codeforces/api/students")

    assert response.status_code == 200
    assert response.get_json() == [{"dl_id": "123456"}]


def test_students_display_contains_dl_id():
    student = Student(1200, "Гомель", "Иванов", "Иван", "ivan", 10,
                      "СШ 1", "Contest", "1700000000", 3, "123456")

    assert Student.display_headers()[0] == "DL_ID"
    dl_id_link = student.display()[StudentFields.DL_ID]
    assert dl_id_link.children == "123456"
    assert dl_id_link.href == "https://dl.gsu.by/report.asp?id=123456"
