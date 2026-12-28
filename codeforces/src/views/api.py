from flask import Blueprint, jsonify, request

import settings
from codeforces.src.database.data_base import DbClient
from codeforces.src.utils.utils import normalize_dl_id


bp = Blueprint("api", __name__, url_prefix="/codeforces/api")
db_client = DbClient(url=settings.cities_path)


@bp.get("/students")
def get_students():
    # Keep the original list endpoint working, while allowing clients that
    # already use it to migrate to the DL_ID existence check.
    if "DL_ID" in request.args or "dl_id" in request.args:
        return _student_exists_response(request.args.get("DL_ID", request.args.get("dl_id")))

    return jsonify([
        student.dict() for student in db_client.students
    ])


@bp.get("/students/exists")
def student_exists():
    """Check whether a student with the given six-digit DL_ID is registered."""
    return _student_exists_response(request.args.get("DL_ID", request.args.get("dl_id")))


@bp.get("/students/<dl_id>")
def student_exists_by_path(dl_id):
    """Path-parameter variant of the DL_ID existence check."""
    return _student_exists_response(dl_id)


def _student_exists_response(dl_id):
    try:
        dl_id = normalize_dl_id(dl_id)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    if not dl_id:
        return jsonify({"error": "DL_ID is required"}), 400

    return jsonify(db_client.has_student_with_dl_id(dl_id))
