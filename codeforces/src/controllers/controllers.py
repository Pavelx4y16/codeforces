import logging
from concurrent.futures import ThreadPoolExecutor

from dash.dependencies import ALL, Input, Output, State
from dash import ctx, no_update

import settings
from codeforces.src.codeforces_api.api import CodeForcesApi, format_exception
from codeforces.src.database.data_base import DbClient
from codeforces.src.database.data_classes import Student
from codeforces.src.utils.dash_utils import show_panel, hide_panel, ComponentIds, VisibleFields
from codeforces.src.utils.layout_settings import get_winter_layout_enabled, set_winter_layout_enabled
from codeforces.src.utils.update_status import ContestUpdateStatus
from codeforces.src.utils.url_state import ViewUrlState
from codeforces.src.utils.utils import normalize_dl_id
from codeforces.src.views.city_table import create_students_table

logger = logging.getLogger(__name__)
db_client = DbClient(url=settings.cities_path)
codeforces_client = CodeForcesApi()
contest_update_status = ContestUpdateStatus()
contest_update_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="contest-update")
codeforces_client.attach(contest_update_status)
DEFAULT_VISIBLE_FIELDS = set(ViewUrlState.DEFAULT_VISIBLE_FIELDS)


def _combine_fio(last_name, first_name):
    return " ".join(str(part).strip() for part in (last_name, first_name)
                    if part is not None and str(part).strip())


def _translate_operation_error(error):
    """Convert operation errors into messages suitable for the Russian UI."""
    message = str(error).strip()

    if message == "DL_ID must contain exactly 6 digits":
        return "DL_ID должен содержать ровно 6 цифр."
    if message.startswith("DL_ID is required"):
        return "DL_ID обязателен и должен содержать ровно 6 цифр."
    if message == "nickname is required" or message == "fill 'nick_name' field":
        return "Никнейм обязателен."
    if message == "grade must be an integer from 0 to 11":
        return "Класс должен быть целым числом от 0 до 11."

    dl_prefix = "student with DL_ID "
    dl_suffix = " already exists"
    if message.startswith(dl_prefix) and message.endswith(dl_suffix):
        dl_id = message[len(dl_prefix):-len(dl_suffix)]
        return f"Ученик с DL_ID {dl_id} уже существует."

    nick_prefix = "student with nickname "
    if message.startswith(nick_prefix) and message.endswith(" already exists"):
        student_nick_name = message[len(nick_prefix):-len(" already exists")]
        return f"Ученик с никнеймом {student_nick_name} уже существует."
    if message.startswith(nick_prefix) and message.endswith(" was not found"):
        student_nick_name = message[len(nick_prefix):-len(" was not found")]
        return f"Ученик с никнеймом {student_nick_name} не найден."

    no_user_prefix = "there is no user with such nick_name: "
    if message.startswith(no_user_prefix):
        student_nick_name = message[len(no_user_prefix):]
        return f"Ученик с никнеймом {student_nick_name} не найден в Codeforces."

    return "Не удалось выполнить операцию. Проверьте введённые данные и попробуйте ещё раз."


def _set_visible_fields(visible_fields):
    if visible_fields is None:
        visible_fields = DEFAULT_VISIBLE_FIELDS
    elif isinstance(visible_fields, str):
        visible_fields = {visible_fields}
    else:
        visible_fields = set(visible_fields)
    Student.view_nick_name = VisibleFields.NICK_NAME.value in visible_fields
    Student.view_dl_id = VisibleFields.DL_ID.value in visible_fields
    Student.view_last_round_attributes = VisibleFields.LAST_ROUND.value in visible_fields
    Student.view_school_attributes = VisibleFields.SCHOOL_NAME.value in visible_fields
    Student.view_grade_attributes = VisibleFields.GRADE.value in visible_fields


def register_callbacks(app):
    @app.callback(Output(ComponentIds.SORT_ORDER_MENU.value, 'value'),
                  Input(ComponentIds.URL.value, 'search'),
                  Input(ComponentIds.SORT_MENU.value, 'value'))
    def sync_sort_order(search, sort_kind):
        if ctx.triggered_id in (None, ComponentIds.URL.value):
            _region, sort, sort_order, _visible_fields = ViewUrlState.parse(search)
            return sort_order
        return ViewUrlState.default_sort_order(sort_kind)

    @app.callback(Output(ComponentIds.URL.value, 'search'),
                  Output(ComponentIds.TABS.value, 'value'),
                  Output(ComponentIds.SORT_MENU.value, 'value'),
                  Output(ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value, 'value'),
                  Input(ComponentIds.URL.value, 'search'),
                  Input(ComponentIds.TABS.value, 'value'),
                  Input(ComponentIds.SORT_MENU.value, 'value'),
                  Input(ComponentIds.SORT_ORDER_MENU.value, 'value'),
                  Input(ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value, 'value'))
    def sync_view_url(search, tab_name, sort_kind, sort_order, visible_fields):
        # URL is the source of truth on direct navigation; controls are the source
        # of truth after the user changes a tab or a sort option.
        if ctx.triggered_id in (None, ComponentIds.URL.value):
            region, sort, sort_order, visible_fields = ViewUrlState.parse(search)
            canonical_search = ViewUrlState.build(region, sort, sort_order, visible_fields)
            url_update = no_update if search == canonical_search else canonical_search
            return url_update, region, sort, visible_fields

        if ctx.triggered_id == ComponentIds.SORT_MENU.value:
            sort_order = ViewUrlState.default_sort_order(sort_kind)

        return (ViewUrlState.build(tab_name, sort_kind, sort_order, visible_fields),
                no_update, no_update, no_update)

    @app.callback(Output(component_id=ComponentIds.UPDATE_CONTESTS_PROGRESS_BAR.value, component_property='value'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_PROGRESS_BAR.value, component_property='style'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_INTERVAL.value, component_property='disabled'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, component_property='style'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_MESSAGE.value, component_property='children'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_BUTTON.value, component_property='disabled'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_INTERVAL.value, component_property='n_intervals'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_BUTTON.value, component_property='n_clicks'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_SUBMIT.value, component_property='n_clicks'),
                  State(component_id=ComponentIds.TABS.value, component_property='value'),
                  prevent_initial_call=True)
    def update_contests_status(_intervals, _button_clicks, _submit_clicks, tab_name):
        trigger_id = ctx.triggered_id
        if trigger_id == ComponentIds.UPDATE_CONTESTS_BUTTON.value:
            start_contests_update(tab_name)
            return 0, show_panel(), False, hide_panel(), no_update, True

        if trigger_id == ComponentIds.UPDATE_CONTESTS_CONFIRM_SUBMIT.value:
            return 0, hide_panel(), True, hide_panel(), no_update, False

        status = contest_update_status.snapshot()
        if status.completed:
            return status.progress, show_panel(), True, show_panel(), status.message, False
        if status.running:
            return status.progress, show_panel(), False, hide_panel(), no_update, True

        return 0, hide_panel(), True, hide_panel(), no_update, False

    @app.callback(Output(component_id=ComponentIds.ADMIN_PANEL.value, component_property='style'),
                  Output(component_id=ComponentIds.VERSION_INFO.value, component_property='style'),
                  Output(component_id=ComponentIds.WINTER_LAYOUT_SWITCHER.value, component_property='style'),
                  Output(component_id=ComponentIds.WINTER_LAYOUT_SWITCHER.value, component_property='value'),
                  State(ComponentIds.PASSWORD_INPUT.value, 'value'),
                  Input(ComponentIds.PASSWORD_BUTTON.value, 'n_clicks'),
                  prevent_initial_call=True)
    def show_admin_panel(password, *args, **kwargs):
        winter_value = ['winter'] if get_winter_layout_enabled() else []
        if password == open('getpass.txt').read():
            return show_panel(), show_panel(), show_panel(), winter_value
        return hide_panel(), hide_panel(), hide_panel(), winter_value

    @app.callback(Output(ComponentIds.SNOW_OVERLAY.value, 'style'),
                  Output(ComponentIds.LAYOUT.value, 'className'),
                  Input(ComponentIds.WINTER_LAYOUT_SWITCHER.value, 'value'),
                  prevent_initial_call=True)
    def toggle_winter_layout(selected_layouts):
        winter_enabled = 'winter' in (selected_layouts or [])
        set_winter_layout_enabled(winter_enabled)
        if winter_enabled:
            return show_panel(), "appLayout winterTheme"
        return hide_panel(), "appLayout"

    @app.callback(Output(ComponentIds.TAB_CONTENT.value, 'children'),
                  Output(ComponentIds.EDIT_TARGET.value, 'data'),
                  Output(ComponentIds.NEW_STUDENT_TARGET.value, 'data'),
                  Output(ComponentIds.DELETE_CONFIRM_DIALOG.value, 'style'),
                  Output(ComponentIds.DELETE_CONFIRM_MESSAGE.value, 'children'),
                  Output(ComponentIds.DELETE_TARGET.value, 'data'),
                  Output(ComponentIds.ERROR_DIALOG.value, 'style'),
                  Output(ComponentIds.ERROR_DIALOG_MESSAGE.value, 'children'),
                  Input(ComponentIds.TABS.value, 'value'),
                  Input(ComponentIds.SORT_MENU.value, 'value'),
                  Input(ComponentIds.SORT_ORDER_MENU.value, 'value'),
                  Input(ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value, 'value'),
                  State(ComponentIds.EDIT_TARGET.value, 'data'),
                  State(ComponentIds.NEW_STUDENT_TARGET.value, 'data'),
                  State(ComponentIds.DELETE_TARGET.value, 'data'),
                  State({'type': ComponentIds.INLINE_NICK_NAME_INPUT.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'value'),
                  State({'type': ComponentIds.INLINE_LAST_NAME_INPUT.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'value'),
                  State({'type': ComponentIds.INLINE_FIRST_NAME_INPUT.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'value'),
                  State({'type': ComponentIds.INLINE_GRADE_INPUT.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'value'),
                  State({'type': ComponentIds.INLINE_SCHOOL_INPUT.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'value'),
                  State({'type': ComponentIds.INLINE_DL_ID_INPUT.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'value'),
                  State({'type': ComponentIds.INLINE_NEW_NICK_INPUT.value,
                         'city': ALL, 'row': 'new'}, 'value'),
                  State({'type': ComponentIds.INLINE_NEW_LAST_NAME_INPUT.value,
                         'city': ALL, 'row': 'new'}, 'value'),
                  State({'type': ComponentIds.INLINE_NEW_FIRST_NAME_INPUT.value,
                         'city': ALL, 'row': 'new'}, 'value'),
                  State({'type': ComponentIds.INLINE_NEW_GRADE_INPUT.value,
                         'city': ALL, 'row': 'new'}, 'value'),
                  State({'type': ComponentIds.INLINE_NEW_SCHOOL_INPUT.value,
                         'city': ALL, 'row': 'new'}, 'value'),
                  State({'type': ComponentIds.INLINE_NEW_DL_ID_INPUT.value,
                         'city': ALL, 'row': 'new'}, 'value'),
                  Input(ComponentIds.GRADES_UP_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.GRADES_DOWN_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.REMOVE_GRADUATED_BUTTON.value, 'n_clicks'),
                  Input({'type': ComponentIds.INLINE_ADD_STUDENT_BUTTON.value, 'city': ALL}, 'n_clicks'),
                  Input({'type': ComponentIds.INLINE_SAVE_NEW_STUDENT_BUTTON.value,
                         'city': ALL, 'row': 'new'}, 'n_clicks'),
                  Input({'type': ComponentIds.INLINE_CANCEL_NEW_STUDENT_BUTTON.value,
                         'city': ALL, 'row': 'new'}, 'n_clicks'),
                  Input({'type': ComponentIds.EDIT_STUDENT_BUTTON.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'n_clicks'),
                  Input({'type': ComponentIds.INLINE_SAVE_STUDENT_BUTTON.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'n_clicks'),
                  Input({'type': ComponentIds.INLINE_CANCEL_STUDENT_BUTTON.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'n_clicks'),
                  Input({'type': ComponentIds.INLINE_REMOVE_STUDENT_BUTTON.value,
                         'city': ALL, 'nick_name': ALL, 'row': ALL}, 'n_clicks'),
                  Input(ComponentIds.DELETE_CONFIRM_SUBMIT.value, 'n_clicks'),
                  Input(ComponentIds.DELETE_CONFIRM_CANCEL.value, 'n_clicks'),
                  Input(ComponentIds.ERROR_DIALOG_CLOSE.value, 'n_clicks'),
                  Input(ComponentIds.ADMIN_PANEL.value, 'style'))
    def process_tab_operations(tab_name, sort_kind, sort_order, visible_fields,
                               edit_target, new_student_target, delete_target,
                               inline_nick_names, inline_last_names, inline_first_names,
                               inline_grades, inline_schools, inline_dl_ids,
                               new_nicks, new_last_names, new_first_names, new_grades, new_schools, new_dl_ids,
                               *args):
        admin_panel_style = args[-1]
        show_edit_actions = not admin_panel_style or admin_panel_style.get('display') != 'none'
        _set_visible_fields(visible_fields)
        delete_dialog_style = hide_panel()
        delete_message = ""
        error_dialog_style = hide_panel()
        operation_error = ""
        active_edit_target = edit_target
        active_new_student_target = new_student_target
        active_delete_target = delete_target
        triggered_id = ctx.triggered_id

        def first_value(values):
            if isinstance(values, (list, tuple)):
                return values[0] if values else None
            return values

        def edit_value(values, current_value):
            if isinstance(values, (list, tuple)):
                if not values:
                    return current_value
                return values[0] if values[0] is not None else ""
            return current_value if values is None else values

        def show_operation_error(error):
            return show_panel(), _translate_operation_error(error)

        if isinstance(triggered_id, dict):
            trigger_type = triggered_id.get('type')
            if trigger_type == ComponentIds.EDIT_STUDENT_BUTTON.value:
                active_edit_target = triggered_id
                active_new_student_target = None
                active_delete_target = None
            elif trigger_type == ComponentIds.INLINE_ADD_STUDENT_BUTTON.value:
                active_edit_target = None
                active_new_student_target = {'city': triggered_id['city']}
            elif trigger_type == ComponentIds.INLINE_SAVE_NEW_STUDENT_BUTTON.value:
                target = new_student_target or triggered_id
                try:
                    add_student(
                        target['city'], first_value(new_nicks),
                        _combine_fio(first_value(new_last_names), first_value(new_first_names)),
                        first_value(new_grades), first_value(new_schools), first_value(new_dl_ids)
                    )
                except Exception as error:
                    active_new_student_target = target
                    error_dialog_style, operation_error = show_operation_error(error)
                else:
                    active_new_student_target = None
            elif trigger_type == ComponentIds.INLINE_CANCEL_NEW_STUDENT_BUTTON.value:
                active_new_student_target = None
            elif trigger_type == ComponentIds.INLINE_CANCEL_STUDENT_BUTTON.value:
                active_edit_target = None
            elif trigger_type == ComponentIds.INLINE_REMOVE_STUDENT_BUTTON.value:
                active_edit_target = None
                active_new_student_target = None
                active_delete_target = triggered_id
                delete_dialog_style = show_panel()
                delete_message = f"Удалить ученика {triggered_id['nick_name']}?"
            elif trigger_type == ComponentIds.INLINE_SAVE_STUDENT_BUTTON.value:
                target = edit_target or triggered_id
                current_student = next(
                    (student for student in db_client.cities.get(target['city'], [])
                     if student.nick_name == target['nick_name']),
                    None,
                )
                try:
                    db_client.update_student(
                        target['city'], target['nick_name'],
                        _combine_fio(first_value(inline_last_names), first_value(inline_first_names)),
                        edit_value(inline_grades, current_student.grade if current_student else None),
                        edit_value(inline_schools, current_student.school_name if current_student else None),
                        edit_value(inline_dl_ids, current_student.dl_id if current_student else None),
                        edit_value(inline_nick_names, target['nick_name'])
                    )
                except Exception as error:
                    active_edit_target = target
                    error_dialog_style, operation_error = show_operation_error(error)
                else:
                    active_edit_target = None
        elif triggered_id:
            if triggered_id in (ComponentIds.DELETE_CONFIRM_SUBMIT.value,
                                ComponentIds.DELETE_CONFIRM_CANCEL.value):
                if triggered_id == ComponentIds.DELETE_CONFIRM_SUBMIT.value and active_delete_target:
                    try:
                        if active_delete_target.get('type') == ComponentIds.REMOVE_GRADUATED_BUTTON.value:
                            remove_graduated_students(active_delete_target['tab_name'])
                        else:
                            remove_student(active_delete_target['city'], active_delete_target['nick_name'])
                    except Exception as error:
                        error_dialog_style, operation_error = show_operation_error(error)
                    finally:
                        active_delete_target = None
                elif triggered_id == ComponentIds.DELETE_CONFIRM_CANCEL.value:
                    active_delete_target = None
                delete_dialog_style = hide_panel()
                delete_message = ""
            elif triggered_id == ComponentIds.ERROR_DIALOG_CLOSE.value:
                error_dialog_style = hide_panel()
                operation_error = ""
            else:
                trigger_id = ComponentIds(triggered_id)
                if trigger_id is ComponentIds.TABS:
                    active_edit_target = None
                    active_new_student_target = None
                    active_delete_target = None
                    delete_dialog_style = hide_panel()
                    delete_message = ""
                elif trigger_id is ComponentIds.GRADES_UP_BUTTON:
                    to_next_grade()
                elif trigger_id is ComponentIds.GRADES_DOWN_BUTTON:
                    to_previous_grade()
                elif trigger_id is ComponentIds.REMOVE_GRADUATED_BUTTON:
                    active_edit_target = None
                    active_new_student_target = None
                    active_delete_target = {
                        'type': ComponentIds.REMOVE_GRADUATED_BUTTON.value,
                        'tab_name': tab_name,
                    }
                    delete_dialog_style = show_panel()
                    delete_message = "Удалить выпускников из текущего списка?"

        if not show_edit_actions:
            active_edit_target = None
            active_new_student_target = None

        return create_students_table(db_client=db_client, current_tab=tab_name, sort_kind=sort_kind,
                                     sort_order=sort_order,
                                     show_edit_actions=show_edit_actions,
                                     editable_student=active_edit_target,
                                     adding_student=active_new_student_target), \
               active_edit_target, active_new_student_target, delete_dialog_style, delete_message, active_delete_target, \
               error_dialog_style, operation_error


def add_student(tab_name, nick_name, fio, grade, school_name, dl_id):
    dl_id = normalize_dl_id(dl_id)
    if not dl_id:
        raise ValueError("DL_ID is required and must contain exactly 6 digits")
    user_info = codeforces_client.get_user_info(nick_name)
    students = [db_client.add_student(tab_name, nick_name, fio, grade, school_name, user_info, dl_id)]

    update_result = codeforces_client.get_users_contests(students)
    db_client.update_users_contests(update_result.contests, students)


def remove_student(tab_name, nick_name):
    db_client.remove_student(tab_name, nick_name)


def update_contests(tab_name):
    students = db_client.students if tab_name == "область" else db_client.cities[tab_name]
    update_result = codeforces_client.get_users_contests(students)
    db_client.update_users_contests(update_result.contests, students)
    return update_result


def start_contests_update(tab_name):
    if not contest_update_status.start():
        return False

    contest_update_executor.submit(run_contests_update, tab_name)
    return True


def run_contests_update(tab_name):
    try:
        update_result = update_contests(tab_name)
    except Exception as error:
        error_message = format_exception(error)
        logger.exception("Contest update failed: %s", error_message)
        contest_update_status.fail(error_message)
    else:
        contest_update_status.finish(
            successful=update_result.successful,
            total=update_result.total,
            errors=update_result.errors,
        )


def to_next_grade():
    db_client.to_next_grade()


def to_previous_grade():
    db_client.to_prev_grade()


def remove_graduated_students(tab_name):
    if tab_name == "область":
        tab_name = None
    db_client.remove_graduated_students(tab_name)
