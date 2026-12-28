from dash import dcc, html

from codeforces.src.database.data_base import DbClient
from codeforces.src.database.data_classes import Student, SortFields, StudentFields
from codeforces.src.utils.dash_utils import ComponentIds, SortOrder


MINIMUM_DL_ID = 0
MAXIMUM_DL_ID = 999999


def _smallest_available_dl_id(db_client):
    used_dl_ids = {
        int(student.dl_id)
        for student in db_client.students
        if isinstance(student.dl_id, str)
        and len(student.dl_id) == 6
        and student.dl_id.isascii()
        and student.dl_id.isdecimal()
    }
    for dl_id in range(MINIMUM_DL_ID, MAXIMUM_DL_ID + 1):
        if dl_id not in used_dl_ids:
            return f"{dl_id:06d}"
    return ""


def _table_fields(adding_student=False):
    fields = []
    if Student.view_dl_id or adding_student:
        fields.append(StudentFields.DL_ID)
    fields.append(StudentFields.RATING)
    if Student.view_city_name:
        fields.append(StudentFields.CITY_NAME)
    fields += [StudentFields.LAST_NAME, StudentFields.FIRST_NAME]
    if Student.view_nick_name or adding_student:
        fields.append(StudentFields.NICK_NAME)

    if Student.view_grade_attributes or adding_student:
        fields.append(StudentFields.GRADE)
    if Student.view_school_attributes or adding_student:
        fields.append(StudentFields.SCHOOL_NAME)
    if Student.view_last_round_attributes:
        fields.append(StudentFields.LAST_ROUND)
    fields += [StudentFields.DATE, StudentFields.ROUNDS_NUMBER]
    return fields


def _table_headers(fields, show_edit_actions):
    headers = [Student.HEADERS[field] for field in fields]
    if show_edit_actions:
        headers.append("Действия")
    return headers


def _inline_input(component_type, city_name, row_number, student, value, input_type="text"):
    component_id = {
        "type": component_type.value,
        "city": city_name,
        "row": row_number,
        "nick_name": student.nick_name,
    }
    properties = {
        "id": component_id,
        "value": value,
        "type": input_type,
        "className": "inlineStudentInput",
    }
    if input_type == "number":
        properties.update({"min": 0, "max": 11})
    if component_type is ComponentIds.INLINE_DL_ID_INPUT:
        properties.update({"maxLength": 6, "pattern": r"[0-9]{6}"})
    return dcc.Input(**properties)


def _editable_cell(student, field, value, city_name, row_number):
    component_by_field = {
        StudentFields.NICK_NAME: (ComponentIds.INLINE_NICK_NAME_INPUT, student.nick_name, "text"),
        StudentFields.LAST_NAME: (ComponentIds.INLINE_LAST_NAME_INPUT, student.last_name, "text"),
        StudentFields.FIRST_NAME: (ComponentIds.INLINE_FIRST_NAME_INPUT, student.first_name, "text"),
        StudentFields.GRADE: (ComponentIds.INLINE_GRADE_INPUT, student.grade, "number"),
        StudentFields.SCHOOL_NAME: (ComponentIds.INLINE_SCHOOL_INPUT, student.school_name, "text"),
        StudentFields.DL_ID: (ComponentIds.INLINE_DL_ID_INPUT, student.dl_id, "text"),
    }
    if field not in component_by_field:
        return value

    component_type, input_value, input_type = component_by_field[field]
    return _inline_input(component_type, city_name, row_number, student, input_value, input_type)


def _student_row(student, fields, row_city, row_number, show_edit_actions, editable_student):
    display_values = student.display()
    fallback_values = {
        StudentFields.DL_ID: student.dl_id,
        StudentFields.LAST_NAME: student.last_name,
        StudentFields.FIRST_NAME: student.first_name,
        StudentFields.NICK_NAME: student.nick_name,
        StudentFields.GRADE: student.grade,
        StudentFields.SCHOOL_NAME: student.school_name,
    }
    is_editing = bool(editable_student and editable_student.get("city") == row_city and
                     editable_student.get("nick_name") == student.nick_name)

    cells = []
    for field in fields:
        value = display_values[field] if field in display_values else fallback_values[field]
        if is_editing:
            value = _editable_cell(student, field, value, row_city, row_number)
        cells.append(html.Td(value, className=f"columnName{field.name.capitalize()}"))

    if show_edit_actions:
        if is_editing:
            actions = [
                html.Button(
                    "Сохранить",
                    id={"type": ComponentIds.INLINE_SAVE_STUDENT_BUTTON.value,
                        "city": row_city, "nick_name": student.nick_name, "row": row_number},
                    title="Сохранить изменения",
                    className="inlineSaveStudentButton"
                ),
                html.Button(
                    "Отмена",
                    id={"type": ComponentIds.INLINE_CANCEL_STUDENT_BUTTON.value,
                        "city": row_city, "nick_name": student.nick_name, "row": row_number},
                    title="Отменить изменения",
                    className="inlineCancelStudentButton"
                ),
            ]
        else:
            actions = [
                html.Button(
                    "✎",
                    id={"type": ComponentIds.EDIT_STUDENT_BUTTON.value,
                        "city": row_city, "nick_name": student.nick_name, "row": row_number},
                    title="Редактировать ученика",
                    className="editStudentButton"
                ),
                html.Button(
                    "Удалить",
                    id={"type": ComponentIds.INLINE_REMOVE_STUDENT_BUTTON.value,
                        "city": row_city, "nick_name": student.nick_name, "row": row_number},
                    title="Удалить ученика",
                    className="inlineRemoveStudentButton"
                ),
            ]
        cells.append(html.Td(html.Div(actions, className="inlineActions")))

    return html.Tr(cells)


def _new_student_input(component_type, city_name, value="", input_type="text"):
    properties = {
        "id": {"type": component_type.value, "city": city_name, "row": "new"},
        "value": value,
        "type": input_type,
        "className": "inlineStudentInput",
    }
    if input_type == "number":
        properties.update({"min": 0, "max": 11})
    if component_type is ComponentIds.INLINE_NEW_DL_ID_INPUT:
        properties.update({"maxLength": 6, "pattern": r"[0-9]{6}"})
    return dcc.Input(**properties)


def _new_student_row(fields, city_name, default_dl_id):
    input_by_field = {
        StudentFields.DL_ID: (ComponentIds.INLINE_NEW_DL_ID_INPUT, "text"),
        StudentFields.LAST_NAME: (ComponentIds.INLINE_NEW_LAST_NAME_INPUT, "text"),
        StudentFields.FIRST_NAME: (ComponentIds.INLINE_NEW_FIRST_NAME_INPUT, "text"),
        StudentFields.NICK_NAME: (ComponentIds.INLINE_NEW_NICK_INPUT, "text"),
        StudentFields.GRADE: (ComponentIds.INLINE_NEW_GRADE_INPUT, "number"),
        StudentFields.SCHOOL_NAME: (ComponentIds.INLINE_NEW_SCHOOL_INPUT, "text"),
    }
    cells = []
    for field in fields:
        if field in input_by_field:
            component_type, input_type = input_by_field[field]
            value = _new_student_input(
                component_type, city_name,
                value=default_dl_id if component_type is ComponentIds.INLINE_NEW_DL_ID_INPUT else "",
                input_type=input_type,
            )
        elif field is StudentFields.CITY_NAME:
            value = city_name.capitalize()
        else:
            value = ""
        cells.append(html.Td(value, className=f"columnName{field.name.capitalize()}"))

    cells.append(html.Td(html.Div([
        html.Button(
            "Сохранить",
            id={"type": ComponentIds.INLINE_SAVE_NEW_STUDENT_BUTTON.value, "city": city_name, "row": "new"},
            title="Сохранить нового учащегося",
            className="inlineSaveStudentButton",
        ),
        html.Button(
            "Отмена",
            id={"type": ComponentIds.INLINE_CANCEL_NEW_STUDENT_BUTTON.value, "city": city_name, "row": "new"},
            title="Отменить добавление",
            className="inlineCancelStudentButton",
        ),
    ], className="inlineActions")))
    return html.Tr(cells, className="newStudentRow")


def create_students_table(db_client: DbClient, current_tab, sort_kind,
                          sort_order=SortOrder.DESCENDING.value, show_edit_actions=False,
                          editable_student=None, adding_student=None):
    if current_tab == "область":
        students = db_client.students
        Student.view_city_name = True
    else:
        Student.view_city_name = False
        students = db_client.cities[current_tab.lower()]

    reverse = sort_order != SortOrder.ASCENDING.value
    students.sort(key=Student.sort_map[SortFields(sort_kind)], reverse=reverse)

    is_adding_student = bool(adding_student and adding_student.get("city") == current_tab.lower())
    fields = _table_fields(is_adding_student)
    headers = _table_headers(fields, show_edit_actions)
    rows = [_student_row(student, fields, student.city_name.lower(), row_number,
                         show_edit_actions, editable_student)
            for row_number, student in enumerate(students)]
    can_add_student = show_edit_actions and current_tab != "область"
    if is_adding_student:
        rows.append(_new_student_row(
            fields, current_tab.lower(), _smallest_available_dl_id(db_client)
        ))

    table = html.Table([
        html.Thead(html.Tr([html.Th(header) for header in headers])),
        html.Tbody(rows)
    ], className="tableStyle")

    children = [table]
    if can_add_student and not is_adding_student:
        children.append(html.Button(
            "Добавить учащегося",
            id={"type": ComponentIds.INLINE_ADD_STUDENT_BUTTON.value, "city": current_tab.lower()},
            className="inlineAddStudentButton",
        ))
    return html.Div(children, className="tableContainer")
