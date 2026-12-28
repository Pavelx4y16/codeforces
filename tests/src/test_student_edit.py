import csv
import json

import pytest
from dash import Dash, html

from codeforces.src.database.data_base import DbClient
from codeforces.src.database.data_classes import Student
from codeforces.src.controllers import controllers
from codeforces.src.codeforces_api.api import ContestUpdateResult
from codeforces.src.utils.dash_utils import ComponentIds, SortOrder, VisibleFields
from codeforces.src.utils import layout_settings
from codeforces.src.views.admin_panel import create_admin_panel
from codeforces.src.views.city_table import create_students_table
from codeforces.src.views.layout import create_layout


def make_student(nick_name, dl_id, city_name="Гомель"):
    return Student(1200, city_name, "Иванов", "Иван", nick_name, 8,
                   "СШ 1", "Contest", "1700000000", 3, dl_id)


def make_db(tmp_path, *students):
    db = object.__new__(DbClient)
    db.url = tmp_path
    db.cities = {}
    for student in students:
        db.cities.setdefault(student.city_name.lower(), []).append(student)
    return db


def dash_callback_request(app, active_id, active_property, edit_target=None, new_student_target=None,
                          delete_target=None,
                          field_values=None):
    callback_key = next(key for key in app.callback_map if ComponentIds.TAB_CONTENT.value in key)
    callback = app.callback_map[callback_key]
    outputs = [{'id': output.component_id, 'property': output.component_property}
               for output in callback['output']]
    field_values = field_values or {}

    inputs = []
    for item in callback['inputs']:
        component_id = item['id']
        value = None
        request_id = component_id
        if component_id == ComponentIds.TABS.value:
            value = "гомель"
        elif component_id == ComponentIds.SORT_MENU.value:
            value = "rating"
        elif component_id == ComponentIds.SORT_ORDER_MENU.value:
            value = SortOrder.DESCENDING.value
        elif component_id == ComponentIds.ADMIN_PANEL.value:
            value = None
        elif isinstance(component_id, str) and component_id.startswith('{'):
            component_type = json.loads(component_id)['type']
            if isinstance(active_id, dict) and component_type == active_id['type']:
                request_id = active_id
                value = [1]
            else:
                value = []
        elif component_id == active_id and item['property'] == active_property:
            value = 1
        inputs.append({'id': request_id, 'property': item['property'], 'value': value})

    states = []
    for item in callback['state']:
        component_id = item['id']
        value = None
        if component_id == ComponentIds.EDIT_TARGET.value:
            value = edit_target
        elif component_id == ComponentIds.NEW_STUDENT_TARGET.value:
            value = new_student_target
        elif component_id == ComponentIds.DELETE_TARGET.value:
            value = delete_target
        elif isinstance(component_id, str) and component_id.startswith('{'):
            component_type = json.loads(component_id)['type']
            value = [field_values[component_type]] if component_type in field_values else []
        states.append({'id': component_id, 'property': item['property'], 'value': value})

    if isinstance(active_id, dict):
        changed_prop_id = json.dumps(active_id, separators=(',', ':')) + f".{active_property}"
    else:
        changed_prop_id = f"{active_id}.{active_property}"
    payload = {
        'output': callback_key,
        'outputs': outputs,
        'inputs': inputs,
        'state': states,
        'changedPropIds': [changed_prop_id],
    }
    with app.server.test_client() as client:
        response = client.post('/_dash-update-component', json=payload)
    assert response.status_code == 200
    return response.get_json()['response']


def test_update_student_changes_editable_fields_and_persists(tmp_path):
    student = make_student("ivan", "123456")
    db = make_db(tmp_path, student)

    updated = db.update_student("гомель", "ivan", "Петров Пётр", 10,
                                "Лицей 1", "654321")

    assert updated is student
    assert student.last_name == "Петров"
    assert student.first_name == "Пётр"
    assert student.grade == 10
    assert student.school_name == "Лицей 1"
    assert student.dl_id == "654321"

    with (tmp_path / "гомель.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.reader(file))
    assert rows[0][-1] == "DL_ID"
    assert rows[1][-1] == "654321"


def test_update_student_changes_nickname_and_persists(tmp_path):
    student = make_student("ivan", "123456")
    db = make_db(tmp_path, student)

    updated = db.update_student("гомель", "ivan", "Петров Пётр", 10,
                                "Лицей 1", "654321", "petr")

    assert updated is student
    assert student.nick_name == "petr"

    with (tmp_path / "гомель.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.reader(file))
    assert rows[1][3] == "petr"


def test_update_student_rejects_duplicate_nickname(tmp_path):
    first = make_student("first", "123456")
    second = make_student("second", "654321")
    db = make_db(tmp_path, first, second)

    with pytest.raises(ValueError, match="already exists"):
        db.update_student("гомель", "first", "Иванов Иван", 8, "СШ 1", "123456", "second")

    assert first.nick_name == "first"


def test_update_student_rejects_duplicate_dl_id(tmp_path):
    first = make_student("first", "123456")
    second = make_student("second", "654321")
    db = make_db(tmp_path, first, second)

    with pytest.raises(ValueError, match="already exists"):
        db.update_student("гомель", "first", "Иванов Иван", 8, "СШ 1", "654321")

    assert first.dl_id == "123456"


def test_update_student_rejects_unknown_student(tmp_path):
    db = make_db(tmp_path, make_student("ivan", "123456"))

    with pytest.raises(ValueError, match="was not found"):
        db.update_student("гомель", "missing", "Иванов Иван", 8, "СШ 1", "654321")


@pytest.mark.parametrize("fio, grade, dl_id", [
    ("Иванов Иван", 12, "123456"),
    ("Иванов Иван", 8, "12345"),
])
def test_update_student_rejects_invalid_values(tmp_path, fio, grade, dl_id):
    student = make_student("ivan", "123456")
    db = make_db(tmp_path, student)

    with pytest.raises(ValueError):
        db.update_student("гомель", "ivan", fio, grade, "СШ 1", dl_id)


def test_students_table_has_edit_action_for_admin_view(tmp_path):
    student = make_student("ivan", "123456")
    db = make_db(tmp_path, student)

    table_container = create_students_table(db, "гомель", "rating", show_edit_actions=True)
    table = table_container.children[0]
    header_row = table.children[0].children.children
    body_row = table.children[1].children[0].children

    assert list(header_row)[-1].children == "Действия"
    assert any(header.children == "Никнейм" for header in header_row)
    assert next(cell.children for cell in body_row
                if cell.className == "columnNameNick_name") == "ivan"
    action_buttons = list(body_row[-1].children.children)
    assert action_buttons[0].id == {
        "type": "edit_student",
        "city": "гомель",
        "nick_name": "ivan",
        "row": 0,
    }
    assert action_buttons[1].id == {
        "type": "inline_remove_student",
        "city": "гомель",
        "nick_name": "ivan",
        "row": 0,
    }
    assert not any(getattr(cell.children, "id", {}).get("type") == "inline_dl_id" for cell in body_row)


def test_students_table_hides_edit_action_for_public_view(tmp_path):
    student = make_student("ivan", "123456")
    db = make_db(tmp_path, student)

    table_container = create_students_table(db, "гомель", "rating")
    table = table_container.children[0]

    assert "Действия" not in [header.children for header in table.children[0].children.children]
    assert "Никнейм" in [header.children for header in table.children[0].children.children]


def test_additional_fields_visibility_checklist_has_all_five_options():
    layout = create_layout()
    controls = layout.children[2]
    visibility_menu = controls.children[1]
    visibility_block = visibility_menu.children[1]
    checklist = visibility_block.children[0]

    assert visibility_menu.children[0].children == "Видимость дополнительных полей"
    assert checklist.id == ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value
    assert checklist.value == [VisibleFields.GRADE.value]
    assert [option["label"] for option in checklist.options] == [
        "DL_ID", "Никнейм", "Последний раунд", "Учебное заведение", "Класс"
    ]


def test_sorting_controls_have_field_and_direction_options():
    layout = create_layout()
    controls = layout.children[2]
    sorting_menu = controls.children[0]
    sorting_block = sorting_menu.children[1]
    field_selector = sorting_block.children[0]
    direction_selector = sorting_block.children[2]

    assert sorting_menu.children[0].children == "Сортировка"
    assert field_selector.id == ComponentIds.SORT_MENU.value
    assert [option["label"] for option in field_selector.options] == [
        "Рейтинг", "ФИО", "Класс", "Дата последнего участия", "Количество раундов"
    ]
    assert direction_selector.id == ComponentIds.SORT_ORDER_MENU.value
    assert [option["label"] for option in direction_selector.options] == [
        "По возрастанию", "По убыванию"
    ]


def test_table_sorting_respects_ascending_and_descending_order(tmp_path):
    low = Student(1000, "Гомель", "А", "Иван", "low", 8,
                  "СШ 1", "Contest", "1700000000", 1, "123456")
    high = Student(2000, "Гомель", "Б", "Пётр", "high", 8,
                   "СШ 1", "Contest", "1700000000", 1, "654321")
    db = make_db(tmp_path, low, high)

    ascending_rows = list(create_students_table(
        db, "гомель", "rating", sort_order=SortOrder.ASCENDING.value
    ).children[0].children[1].children)
    descending_rows = list(create_students_table(
        db, "гомель", "rating", sort_order=SortOrder.DESCENDING.value
    ).children[0].children[1].children)

    assert [row.children[1].children for row in ascending_rows] == [1000, 2000]
    assert [row.children[1].children for row in descending_rows] == [2000, 1000]


def test_additional_fields_visibility_controls_columns_independently(tmp_path):
    previous_values = (
        Student.view_nick_name,
        Student.view_dl_id,
        Student.view_last_round_attributes,
        Student.view_school_attributes,
        Student.view_grade_attributes,
    )
    try:
        Student.view_nick_name = True
        Student.view_dl_id = False
        Student.view_last_round_attributes = False
        Student.view_school_attributes = False
        Student.view_grade_attributes = True

        db = make_db(tmp_path, make_student("ivan", "123456"))
        table = create_students_table(db, "гомель", "rating").children[0]
        headers = [header.children for header in table.children[0].children.children]

        assert "Никнейм" in headers
        assert "DL_ID" not in headers
        assert "Класс" in headers
        assert "Последний раунд" not in headers
        assert "Учебное заведение" not in headers
    finally:
        (Student.view_nick_name,
         Student.view_dl_id,
         Student.view_last_round_attributes,
         Student.view_school_attributes,
         Student.view_grade_attributes) = previous_values


def test_admin_table_has_add_button_below_the_table(tmp_path):
    db = make_db(tmp_path, make_student("ivan", "123456"))

    table_container = create_students_table(db, "гомель", "rating", show_edit_actions=True)

    assert table_container.children[1].id == {
        "type": "inline_add_student",
        "city": "гомель",
    }


def test_new_student_row_is_appended_only_after_add_is_started(tmp_path):
    db = make_db(tmp_path, make_student("ivan", "123456"))

    table_container = create_students_table(
        db, "гомель", "rating", show_edit_actions=True,
        adding_student={"city": "гомель"},
    )
    table = table_container.children[0]
    rows = list(table.children[1].children)
    new_row = rows[-1]

    assert new_row.className == "newStudentRow"
    input_types = {cell.children.id["type"] for cell in new_row.children
                   if hasattr(cell.children, "id") and isinstance(cell.children.id, dict)}
    assert input_types == {
        "inline_new_dl_id", "inline_new_last_name", "inline_new_first_name",
        "inline_new_nick", "inline_new_grade", "inline_new_school",
    }
    dl_id_input = next(cell.children for cell in new_row.children
                       if getattr(cell.children, "id", {}).get("type") == "inline_new_dl_id")
    assert dl_id_input.value == "000000"
    actions = list(new_row.children[-1].children.children)
    assert [button.id["type"] for button in actions] == [
        "inline_save_new_student", "inline_cancel_new_student"
    ]
    assert len(table_container.children) == 1


def test_new_student_row_prefills_the_smallest_unused_dl_id_across_cities(tmp_path):
    first = make_student("first", "000000", city_name="Гомель")
    second = make_student("second", "000002", city_name="Мозырь")
    db = make_db(tmp_path, first, second)

    table_container = create_students_table(
        db, "гомель", "rating", show_edit_actions=True,
        adding_student={"city": "гомель"},
    )
    new_row = list(table_container.children[0].children[1].children)[-1]
    dl_id_input = next(cell.children for cell in new_row.children
                       if getattr(cell.children, "id", {}).get("type") == "inline_new_dl_id")

    assert dl_id_input.value == "000001"


def test_only_selected_student_row_becomes_editable(tmp_path):
    first = make_student("ivan", "123456")
    second = make_student("petr", "654321")
    db = make_db(tmp_path, first, second)

    table_container = create_students_table(
        db, "гомель", "rating", show_edit_actions=True,
        editable_student={"city": "гомель", "nick_name": "ivan", "row": 0},
    )
    rows = list(table_container.children[0].children[1].children)

    editable_rows = [row for row in rows if any(
        getattr(cell.children, "id", {}).get("type") == "inline_dl_id" for cell in row.children
    )]
    assert len(editable_rows) == 1
    actions = list(editable_rows[0].children[-1].children.children)
    assert [button.id["type"] for button in actions] == [
        "inline_save_student", "inline_cancel_student"
    ]
    assert actions[0].id["nick_name"] == "ivan"
    assert any(getattr(cell.children, "id", {}).get("type") == "inline_nick_name"
               for cell in editable_rows[0].children)


def test_region_inline_edit_keeps_the_student_city(tmp_path):
    student = make_student("ivan", "123456", city_name="Гомель")
    db = make_db(tmp_path, student)

    table_container = create_students_table(db, "область", "rating", show_edit_actions=True)
    table = table_container.children[0]
    first_row = list(table.children[1].children)[0]
    action_buttons = list(first_row.children[-1].children.children)

    assert action_buttons[0].id["city"] == "гомель"


def test_admin_panel_contains_row_edit_state_and_delete_confirmation():
    panel = create_admin_panel()

    component_ids = {getattr(child, "id", None) for child in panel.children}
    assert ComponentIds.EDIT_TARGET.value in component_ids
    assert ComponentIds.NEW_STUDENT_TARGET.value in component_ids
    assert ComponentIds.DELETE_TARGET.value in component_ids
    assert ComponentIds.DELETE_CONFIRM_DIALOG.value in component_ids
    assert ComponentIds.ERROR_DIALOG.value in component_ids


def test_admin_dialogs_have_user_friendly_titles():
    panel = create_admin_panel()

    titles = {
        child.id: child.children.children[0].children
        for child in panel.children
        if getattr(child, "id", None) in {
            ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value,
            ComponentIds.DELETE_CONFIRM_DIALOG.value,
            ComponentIds.ERROR_DIALOG.value,
        }
    }

    assert titles == {
        ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value: "Результат обновления",
        ComponentIds.DELETE_CONFIRM_DIALOG.value: "Внимание!",
        ComponentIds.ERROR_DIALOG.value: "Проверьте правильность данных",
    }


def test_admin_actions_are_grouped_into_titled_blocks():
    panel = create_admin_panel()
    admin_controls = next(child for child in panel.children
                          if getattr(child, "className", None) == "adminControlBlock")

    assert admin_controls.children[0].children == "Административные действия"
    assert [button.id for button in admin_controls.children[1].children[:4]] == [
        ComponentIds.UPDATE_CONTESTS_BUTTON.value,
        ComponentIds.GRADES_UP_BUTTON.value,
        ComponentIds.GRADES_DOWN_BUTTON.value,
        ComponentIds.REMOVE_GRADUATED_BUTTON.value,
    ]
    assert admin_controls.children[1].children[0].className == \
           "buttonStyle adminActionButton adminActionButtonSuccess"
    assert admin_controls.children[1].children[1].className == \
           "SbuttonStyle adminActionButton adminActionButtonSecondary"
    assert admin_controls.children[1].children[3].className == \
           "SbuttonStyle adminActionButton adminActionButtonDanger"


def test_top_control_blocks_are_ordered_left_to_right():
    layout = create_layout()
    controls = layout.children[2]

    assert [getattr(child, "className", None) for child in controls.children[:3]] == [
        "controlMenuDetails", "controlMenuDetails", "controlMenuDetails adminKeyDetails"
    ]
    assert controls.children[0].children[0].children == "Сортировка"
    assert controls.children[1].children[0].children == "Видимость дополнительных полей"
    assert controls.children[2].children[0].children == "Ключ для админа"
    assert controls.children[3].id == ComponentIds.ADMIN_PANEL.value


def test_version_info_is_hidden_until_admin_mode_is_enabled():
    layout = create_layout()
    version_footer = next(child for child in layout.children
                          if getattr(child, "id", None) == ComponentIds.VERSION_INFO.value)
    winter_switcher = next(child for child in layout.children
                           if getattr(child, "id", None) == ComponentIds.WINTER_LAYOUT_SWITCHER.value)

    assert layout.className == "appLayout winterTheme"
    assert version_footer.style == {"display": "none"}
    assert winter_switcher.style == {"display": "none"}
    assert winter_switcher.value == ["winter"]
    assert winter_switcher.options == [{"label": "Зимнее оформление", "value": "winter"}]

    app = Dash(__name__)
    controllers.register_callbacks(app)
    callback = next(callback for callback_key, callback in app.callback_map.items()
                    if ComponentIds.ADMIN_PANEL.value in callback_key and
                    any(output.component_id == ComponentIds.VERSION_INFO.value
                        for output in (callback["output"] if isinstance(callback["output"], list)
                                       else [callback["output"]])))
    outputs = callback["output"] if isinstance(callback["output"], list) else [callback["output"]]

    assert any(output.component_id == ComponentIds.VERSION_INFO.value and
               output.component_property == "style" for output in outputs)
    assert any(output.component_id == ComponentIds.WINTER_LAYOUT_SWITCHER.value and
               output.component_property == "style" for output in outputs)
    assert any(output.component_id == ComponentIds.WINTER_LAYOUT_SWITCHER.value and
               output.component_property == "value" for output in outputs)


def test_winter_layout_switcher_controls_the_snow_overlay(monkeypatch):
    app = Dash(__name__)
    app.layout = html.Div()
    controllers.register_callbacks(app)
    saved_values = []
    monkeypatch.setattr(controllers, "set_winter_layout_enabled",
                        lambda enabled: saved_values.append(enabled) or enabled)

    callback = next(callback for callback_key, callback in app.callback_map.items()
                    if ComponentIds.SNOW_OVERLAY.value in callback_key)
    inputs = callback["inputs"]
    outputs = callback["output"] if isinstance(callback["output"], list) else [callback["output"]]

    assert inputs == [{"id": ComponentIds.WINTER_LAYOUT_SWITCHER.value,
                      "property": "value"}]
    assert [(output.component_id, output.component_property) for output in outputs] == [
        (ComponentIds.SNOW_OVERLAY.value, "style"),
        (ComponentIds.LAYOUT.value, "className"),
    ]

    def switch_layout(value):
        callback_key = next(key for key in app.callback_map
                            if ComponentIds.SNOW_OVERLAY.value in key)
        callback = app.callback_map[callback_key]
        callback_outputs = [{"id": output.component_id, "property": output.component_property}
                            for output in callback["output"]]
        payload = {
            "output": callback_key,
            "outputs": callback_outputs,
            "inputs": [{"id": ComponentIds.WINTER_LAYOUT_SWITCHER.value,
                        "property": "value", "value": value}],
            "state": [],
            "changedPropIds": [f"{ComponentIds.WINTER_LAYOUT_SWITCHER.value}.value"],
        }
        with app.server.test_client() as client:
            response = client.post('/_dash-update-component', json=payload)
        assert response.status_code == 200
        return response.get_json()["response"]

    winter_response = switch_layout(["winter"])
    assert winter_response[ComponentIds.SNOW_OVERLAY.value] == {"style": None}
    assert winter_response[ComponentIds.LAYOUT.value] == {"className": "appLayout winterTheme"}

    normal_response = switch_layout([])
    assert normal_response[ComponentIds.SNOW_OVERLAY.value] == {"style": {"display": "none"}}
    assert normal_response[ComponentIds.LAYOUT.value] == {"className": "appLayout"}
    assert saved_values == [True, False]


def test_layout_contains_a_non_interactive_new_year_snow_overlay():
    layout = create_layout()
    snow_overlay = next(child for child in layout.children
                        if getattr(child, "className", None) == "snowOverlay")

    assert snow_overlay.to_plotly_json()["props"]["aria-hidden"] == "true"
    assert [layer.className for layer in snow_overlay.children] == [
        "snowLayer snowLayerNear",
        "snowLayer snowLayerMiddle",
        "snowLayer snowLayerFar",
    ]


def test_winter_layout_preference_is_persisted_and_used_on_page_load(monkeypatch, tmp_path):
    settings_path = tmp_path / "layout_settings.json"
    monkeypatch.setattr(layout_settings.settings, "layout_settings_path", settings_path)

    assert layout_settings.get_winter_layout_enabled() is True
    layout_settings.set_winter_layout_enabled(False)

    layout = create_layout()
    winter_switcher = next(child for child in layout.children
                           if getattr(child, "id", None) == ComponentIds.WINTER_LAYOUT_SWITCHER.value)
    snow_overlay = next(child for child in layout.children
                        if getattr(child, "className", None) == "snowOverlay")

    assert layout_settings.get_winter_layout_enabled() is False
    assert layout.className == "appLayout"
    assert winter_switcher.value == []
    assert snow_overlay.style == {"display": "none"}


def test_row_edit_and_delete_actions_are_inputs_for_the_students_table_callback():
    app = Dash(__name__)
    controllers.register_callbacks(app)

    callback = next(callback for callback_key, callback in app.callback_map.items()
                    if ComponentIds.TAB_CONTENT.value in callback_key)
    inputs = [input_["id"] for input_ in callback["inputs"]]
    states = [state["id"] for state in callback["state"]]
    outputs = callback["output"] if isinstance(callback["output"], list) else [callback["output"]]

    assert any(ComponentIds.EDIT_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert any(ComponentIds.INLINE_SAVE_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert any(ComponentIds.INLINE_CANCEL_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert any(ComponentIds.INLINE_REMOVE_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert any(ComponentIds.INLINE_ADD_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert any(ComponentIds.INLINE_SAVE_NEW_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert any(ComponentIds.INLINE_CANCEL_NEW_STUDENT_BUTTON.value in input_ for input_ in inputs)
    assert ComponentIds.SORT_ORDER_MENU.value in inputs
    assert ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value in inputs
    assert any(ComponentIds.INLINE_NICK_NAME_INPUT.value in state for state in states)
    assert ComponentIds.DELETE_CONFIRM_SUBMIT.value in inputs
    assert ComponentIds.DELETE_CONFIRM_CANCEL.value in inputs
    assert ComponentIds.ERROR_DIALOG_CLOSE.value in inputs
    assert any(output.component_id == ComponentIds.DELETE_CONFIRM_DIALOG.value and
               output.component_property == "style"
               for output in outputs)
    assert any(output.component_id == ComponentIds.DELETE_CONFIRM_MESSAGE.value and
               output.component_property == "children"
               for output in outputs)
    assert any(output.component_id == ComponentIds.NEW_STUDENT_TARGET.value and
               output.component_property == "data"
               for output in outputs)
    assert any(output.component_id == ComponentIds.ERROR_DIALOG.value and
               output.component_property == "style"
               for output in outputs)
    assert any(output.component_id == ComponentIds.ERROR_DIALOG_MESSAGE.value and
               output.component_property == "children"
               for output in outputs)


def test_remove_graduated_students_requires_confirmation(monkeypatch):
    student = make_student("ivan", "123456")

    class CallbackDb:
        cities = {"гомель": [student]}

        @property
        def students(self):
            return [student]

    calls = []
    monkeypatch.setattr(controllers, "db_client", CallbackDb())
    monkeypatch.setattr(controllers, "remove_graduated_students", lambda tab_name: calls.append(tab_name))
    app = Dash(__name__, suppress_callback_exceptions=True)
    app.layout = html.Div()
    controllers.register_callbacks(app)

    dialog_response = dash_callback_request(
        app, ComponentIds.REMOVE_GRADUATED_BUTTON.value, "n_clicks"
    )
    assert dialog_response[ComponentIds.DELETE_CONFIRM_DIALOG.value] == {"style": None}
    assert dialog_response[ComponentIds.DELETE_CONFIRM_MESSAGE.value] == {
        "children": "Удалить выпускников из текущего списка?"
    }
    assert dialog_response[ComponentIds.DELETE_TARGET.value]["data"] == {
        "type": ComponentIds.REMOVE_GRADUATED_BUTTON.value,
        "tab_name": "гомель",
    }

    cancel_response = dash_callback_request(
        app, ComponentIds.DELETE_CONFIRM_CANCEL.value, "n_clicks",
        delete_target=dialog_response[ComponentIds.DELETE_TARGET.value]["data"],
    )
    assert cancel_response[ComponentIds.DELETE_CONFIRM_DIALOG.value] == {"style": {"display": "none"}}
    assert cancel_response[ComponentIds.DELETE_CONFIRM_MESSAGE.value] == {"children": ""}
    assert calls == []

    dialog_response = dash_callback_request(
        app, ComponentIds.REMOVE_GRADUATED_BUTTON.value, "n_clicks"
    )
    confirm_response = dash_callback_request(
        app, ComponentIds.DELETE_CONFIRM_SUBMIT.value, "n_clicks",
        delete_target=dialog_response[ComponentIds.DELETE_TARGET.value]["data"],
    )
    assert confirm_response[ComponentIds.DELETE_CONFIRM_DIALOG.value] == {"style": {"display": "none"}}
    assert confirm_response[ComponentIds.DELETE_CONFIRM_MESSAGE.value] == {"children": ""}
    assert calls == ["гомель"]


def test_inline_new_student_flow_uses_the_existing_add_operation(monkeypatch):
    student = make_student("ivan", "123456")

    class CallbackDb:
        cities = {"гомель": [student]}

        @property
        def students(self):
            return [student]

    calls = []
    monkeypatch.setattr(controllers, "db_client", CallbackDb())
    monkeypatch.setattr(controllers, "add_student", lambda *args: calls.append(args))
    app = Dash(__name__, suppress_callback_exceptions=True)
    app.layout = html.Div()
    controllers.register_callbacks(app)

    add_id = {"type": "inline_add_student", "city": "гомель"}
    add_response = dash_callback_request(app, add_id, "n_clicks")
    assert add_response[ComponentIds.NEW_STUDENT_TARGET.value]["data"] == {"city": "гомель"}

    save_id = {"type": "inline_save_new_student", "city": "гомель", "row": "new"}
    save_response = dash_callback_request(
        app, save_id, "n_clicks", new_student_target={"city": "гомель"},
        field_values={
            "inline_new_nick": "new_ivan",
            "inline_new_last_name": "Петров",
            "inline_new_first_name": "Пётр",
            "inline_new_grade": 9,
            "inline_new_school": "Лицей 1",
            "inline_new_dl_id": "654321",
        },
    )
    assert save_response[ComponentIds.NEW_STUDENT_TARGET.value]["data"] is None
    assert calls == [("гомель", "new_ivan", "Петров Пётр", 9, "Лицей 1", "654321")]


def test_row_edit_save_and_delete_confirmation_flow(monkeypatch):
    student = make_student("ivan", "123456")

    class CallbackDb:
        cities = {"гомель": [student]}
        update_calls = []
        remove_calls = []

        @property
        def students(self):
            return [student]

        def update_student(self, *args):
            self.update_calls.append(args)

        def remove_student(self, city_name, nick_name):
            self.remove_calls.append((city_name, nick_name))

    callback_db = CallbackDb()
    monkeypatch.setattr(controllers, "db_client", callback_db)
    app = Dash(__name__, suppress_callback_exceptions=True)
    app.layout = html.Div()
    controllers.register_callbacks(app)

    edit_id = {"type": "edit_student", "city": "гомель", "nick_name": "ivan", "row": 0}
    edit_response = dash_callback_request(app, edit_id, "n_clicks")
    assert edit_response[ComponentIds.EDIT_TARGET.value]["data"] == edit_id

    save_id = {"type": "inline_save_student", "city": "гомель", "nick_name": "ivan", "row": 0}
    save_response = dash_callback_request(
        app, save_id, "n_clicks", edit_target=edit_id,
        field_values={
            "inline_nick_name": "petr",
            "inline_last_name": "Петров",
            "inline_first_name": "Пётр",
            "inline_grade": 10,
            "inline_school": "Лицей 1",
            "inline_dl_id": "654321",
        },
    )
    assert save_response[ComponentIds.EDIT_TARGET.value]["data"] is None
    assert callback_db.update_calls == [
        ("гомель", "ivan", "Петров Пётр", 10, "Лицей 1", "654321", "petr")
    ]

    remove_id = {"type": "inline_remove_student", "city": "гомель", "nick_name": "ivan", "row": 0}
    dialog_response = dash_callback_request(app, remove_id, "n_clicks")
    assert dialog_response[ComponentIds.DELETE_CONFIRM_DIALOG.value] == {"style": None}
    assert dialog_response[ComponentIds.DELETE_CONFIRM_MESSAGE.value] == {
        "children": "Удалить ученика ivan?"
    }
    assert dialog_response[ComponentIds.DELETE_TARGET.value]["data"] == remove_id

    cancel_response = dash_callback_request(
        app, ComponentIds.DELETE_CONFIRM_CANCEL.value, "n_clicks",
        delete_target=remove_id,
    )
    assert cancel_response[ComponentIds.DELETE_CONFIRM_DIALOG.value] == {"style": {"display": "none"}}
    assert cancel_response[ComponentIds.DELETE_CONFIRM_MESSAGE.value] == {"children": ""}
    assert callback_db.remove_calls == []

    dialog_response = dash_callback_request(app, remove_id, "n_clicks")
    confirm_response = dash_callback_request(
        app, ComponentIds.DELETE_CONFIRM_SUBMIT.value, "n_clicks",
        delete_target=dialog_response[ComponentIds.DELETE_TARGET.value]["data"],
    )
    assert confirm_response[ComponentIds.DELETE_CONFIRM_DIALOG.value] == {"style": {"display": "none"}}
    assert confirm_response[ComponentIds.DELETE_CONFIRM_MESSAGE.value] == {"children": ""}
    assert callback_db.remove_calls == [("гомель", "ivan")]


def test_add_edit_and_delete_errors_open_the_error_dialog(monkeypatch):
    student = make_student("ivan", "123456")

    class ErrorDb:
        cities = {"гомель": [student]}

        @property
        def students(self):
            return [student]

        def update_student(self, *args):
            raise ValueError("DL_ID must contain exactly 6 digits")

    monkeypatch.setattr(controllers, "db_client", ErrorDb())
    app = Dash(__name__, suppress_callback_exceptions=True)
    app.layout = html.Div()
    controllers.register_callbacks(app)

    edit_id = {"type": "inline_save_student", "city": "гомель", "nick_name": "ivan", "row": 0}
    edit_response = dash_callback_request(
        app, edit_id, "n_clicks",
        edit_target={"type": "edit_student", "city": "гомель", "nick_name": "ivan", "row": 0},
        field_values={
            "inline_nick_name": "ivan",
            "inline_last_name": "Иванов",
            "inline_first_name": "Иван",
            "inline_grade": 8,
            "inline_school": "СШ 1",
            "inline_dl_id": "12345",
        },
    )
    assert edit_response[ComponentIds.ERROR_DIALOG.value] == {"style": None}
    assert edit_response[ComponentIds.ERROR_DIALOG_MESSAGE.value] == {
        "children": "DL_ID должен содержать ровно 6 цифр."
    }
    assert edit_response[ComponentIds.EDIT_TARGET.value]["data"]["nick_name"] == "ivan"

    def fail_add(*args):
        raise ValueError("student with nickname ivan already exists")

    monkeypatch.setattr(controllers, "add_student", fail_add)
    add_id = {"type": "inline_save_new_student", "city": "гомель", "row": "new"}
    add_response = dash_callback_request(
        app, add_id, "n_clicks", new_student_target={"city": "гомель"},
        field_values={
            "inline_new_nick": "ivan",
            "inline_new_last_name": "Иванов",
            "inline_new_first_name": "Иван",
            "inline_new_grade": 8,
            "inline_new_school": "СШ 1",
            "inline_new_dl_id": "123456",
        },
    )
    assert add_response[ComponentIds.ERROR_DIALOG.value] == {"style": None}
    assert add_response[ComponentIds.ERROR_DIALOG_MESSAGE.value] == {
        "children": "Ученик с никнеймом ivan уже существует."
    }

    def fail_remove(*args):
        raise OSError("database is unavailable")

    monkeypatch.setattr(controllers, "remove_student", fail_remove)
    delete_id = {"type": "inline_remove_student", "city": "гомель", "nick_name": "ivan", "row": 0}
    delete_response = dash_callback_request(
        app, ComponentIds.DELETE_CONFIRM_SUBMIT.value, "n_clicks",
        delete_target=delete_id,
    )
    assert delete_response[ComponentIds.ERROR_DIALOG.value] == {"style": None}
    assert delete_response[ComponentIds.ERROR_DIALOG_MESSAGE.value] == {
        "children": "Не удалось выполнить операцию. Проверьте введённые данные и попробуйте ещё раз."
    }

    close_response = dash_callback_request(
        app, ComponentIds.ERROR_DIALOG_CLOSE.value, "n_clicks"
    )
    assert close_response[ComponentIds.ERROR_DIALOG.value] == {"style": {"display": "none"}}
    assert close_response[ComponentIds.ERROR_DIALOG_MESSAGE.value] == {"children": ""}


def test_add_student_controller_passes_dl_id_to_database(monkeypatch):
    calls = {}

    class FakeCodeforcesClient:
        def get_user_info(self, nick_name):
            calls["user"] = nick_name
            return {"rating": 1200}

        def get_users_contests(self, students):
            calls["contests"] = students
            return ContestUpdateResult()

    class FakeDbClient:
        def add_student(self, city_name, nick_name, fio, grade, school_name, user_info, dl_id):
            calls["student"] = (city_name, nick_name, fio, grade, school_name, user_info, dl_id)
            return make_student(nick_name, dl_id)

        def update_users_contests(self, contests, students):
            calls["saved_contests"] = (contests, students)

    monkeypatch.setattr(controllers, "codeforces_client", FakeCodeforcesClient())
    monkeypatch.setattr(controllers, "db_client", FakeDbClient())

    controllers.add_student("гомель", "ivan", "Иванов Иван", 8, "СШ 1", "654321")

    assert calls["student"][-1] == "654321"
    assert calls["user"] == "ivan"


def test_add_student_controller_requires_dl_id(monkeypatch):
    monkeypatch.setattr(controllers, "codeforces_client", None)

    with pytest.raises(ValueError, match="DL_ID"):
        controllers.add_student("гомель", "ivan", "Иванов Иван", 8, "СШ 1", "12345")
