from codeforces.src.utils.url_state import ViewUrlState
from dash import Dash, html

from codeforces.src.controllers import controllers
from codeforces.src.utils.dash_utils import ComponentIds


def invoke_url_sync_callback(app, active_id, search, sort, sort_order, visible_fields):
    callback_key = next(callback_key for callback_key in app.callback_map
                        if f"{ComponentIds.URL.value}.search" in callback_key)
    callback = app.callback_map[callback_key]
    outputs = [{'id': output.component_id, 'property': output.component_property}
               for output in callback['output']]
    values = {
        ComponentIds.URL.value: search,
        ComponentIds.TABS.value: "гомель",
        ComponentIds.SORT_MENU.value: sort,
        ComponentIds.SORT_ORDER_MENU.value: sort_order,
        ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value: visible_fields,
    }
    inputs = [
        {'id': item['id'], 'property': item['property'], 'value': values[item['id']]}
        for item in callback['inputs']
    ]
    payload = {
        'output': callback_key,
        'outputs': outputs,
        'inputs': inputs,
        'state': [],
        'changedPropIds': [f"{active_id}.value"],
    }
    with app.server.test_client() as client:
        response = client.post('/_dash-update-component', json=payload)
    assert response.status_code == 200
    return response.get_json()['response']


def invoke_sort_order_callback(app, active_id, search, sort):
    callback_key = next(callback_key for callback_key in app.callback_map
                        if f"{ComponentIds.SORT_ORDER_MENU.value}.value" in callback_key)
    callback = app.callback_map[callback_key]
    output = callback['output']
    outputs = {
        'id': output.component_id,
        'property': output.component_property,
    }
    values = {
        ComponentIds.URL.value: search,
        ComponentIds.SORT_MENU.value: sort,
    }
    inputs = [
        {'id': item['id'], 'property': item['property'], 'value': values[item['id']]}
        for item in callback['inputs']
    ]
    payload = {
        'output': callback_key,
        'outputs': outputs,
        'inputs': inputs,
        'state': [],
        'changedPropIds': [f"{active_id}.value"],
    }
    with app.server.test_client() as client:
        response = client.post('/_dash-update-component', json=payload)
    assert response.status_code == 200
    return response.get_json()['response']


def test_parse_view_url():
    assert ViewUrlState.parse("?region=mozyr&sort=fio&order=asc") == \
           ("мозырь", "fio", "asc", ["grade"])


def test_parse_view_url_restores_visible_fields():
    assert ViewUrlState.parse("?fields=grade,nick_name") == \
           ("гомель", "rating", "desc", ["nick_name", "grade"])


def test_parse_view_url_uses_sort_specific_default_order():
    assert ViewUrlState.parse("?sort=fio")[2] == "asc"
    for sort in ("rating", "grade", "date", "rounds_number"):
        assert ViewUrlState.parse(f"?sort={sort}")[2] == "desc"


def test_parse_view_url_uses_rating_desc_and_grade_as_defaults():
    assert ViewUrlState.parse("") == ("гомель", "rating", "desc", ["grade"])


def test_parse_view_url_preserves_no_visible_fields():
    assert ViewUrlState.parse("?fields=") == ("гомель", "rating", "desc", [])


def test_parse_view_url_uses_defaults_for_unknown_values():
    assert ViewUrlState.parse("?region=unknown&sort=unknown&order=unknown&fields=unknown") == \
           ("гомель", "rating", "desc", ["grade"])


def test_build_view_url_uses_stable_slugs():
    assert ViewUrlState.build("область", "rounds_number", "asc", ["grade", "nick_name"]) == \
           "?region=oblast&sort=rounds_number&order=asc&fields=nick_name%2Cgrade"


def test_build_view_url_uses_sort_specific_default_order():
    assert "order=asc" in ViewUrlState.build("гомель", "fio")
    assert "order=desc" in ViewUrlState.build("гомель", "rating")


def test_url_sync_callback_reads_and_writes_visible_fields():
    app = Dash(__name__)
    controllers.register_callbacks(app)

    callback = next(callback for callback_key, callback in app.callback_map.items()
                    if f"{ComponentIds.URL.value}.search" in callback_key)
    inputs = [input_["id"] for input_ in callback["inputs"]]
    outputs = callback["output"] if isinstance(callback["output"], list) else [callback["output"]]

    assert ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value in inputs
    assert any(output.component_id == ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value and
               output.component_property == "value"
               for output in outputs)


def test_changing_sort_field_switches_to_its_default_order():
    app = Dash(__name__)
    app.layout = html.Div()
    controllers.register_callbacks(app)

    response = invoke_sort_order_callback(
        app, ComponentIds.SORT_MENU.value,
        "?region=gomel&sort=rating&order=desc&fields=grade", "fio"
    )

    assert response[ComponentIds.SORT_ORDER_MENU.value]["value"] == "asc"
