import logging
from concurrent.futures import ThreadPoolExecutor

from dash.dependencies import Input, Output, State
from dash import ctx, no_update

import settings
from codeforces.src.codeforces_api.api import CodeForcesApi, format_exception
from codeforces.src.database.data_base import DbClient
from codeforces.src.database.data_classes import Student
from codeforces.src.utils.dash_utils import show_panel, hide_panel, ComponentIds
from codeforces.src.utils.update_status import ContestUpdateStatus
from codeforces.src.utils.url_state import ViewUrlState
from codeforces.src.views.city_table import create_students_table

logger = logging.getLogger(__name__)
db_client = DbClient(url=settings.cities_path)
codeforces_client = CodeForcesApi()
contest_update_status = ContestUpdateStatus()
contest_update_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="contest-update")
codeforces_client.attach(contest_update_status)


def register_callbacks(app):
    @app.callback(Output(ComponentIds.URL.value, 'search'),
                  Output(ComponentIds.TABS.value, 'value'),
                  Output(ComponentIds.SORT_MENU.value, 'value'),
                  Input(ComponentIds.URL.value, 'search'),
                  Input(ComponentIds.TABS.value, 'value'),
                  Input(ComponentIds.SORT_MENU.value, 'value'))
    def sync_view_url(search, tab_name, sort_kind):
        # URL is the source of truth on direct navigation; controls are the source
        # of truth after the user changes a tab or a sort option.
        if ctx.triggered_id in (None, ComponentIds.URL.value):
            region, sort = ViewUrlState.parse(search)
            canonical_search = ViewUrlState.build(region, sort)
            url_update = no_update if search == canonical_search else canonical_search
            return url_update, region, sort

        return ViewUrlState.build(tab_name, sort_kind), no_update, no_update

    @app.callback(Output(component_id=ComponentIds.UPDATE_CONTESTS_PROGRESS_BAR.value, component_property='value'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_PROGRESS_BAR.value, component_property='style'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_INTERVAL.value, component_property='disabled'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, component_property='displayed'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, component_property='message'),
                  Output(component_id=ComponentIds.UPDATE_CONTESTS_BUTTON.value, component_property='disabled'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_INTERVAL.value, component_property='n_intervals'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_BUTTON.value, component_property='n_clicks'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, component_property='submit_n_clicks'),
                  Input(component_id=ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, component_property='cancel_n_clicks'),
                  State(component_id=ComponentIds.TABS.value, component_property='value'),
                  prevent_initial_call=True)
    def update_contests_status(_intervals, _button_clicks, _submit_clicks, _cancel_clicks, tab_name):
        trigger_id = ComponentIds(ctx.triggered_id)
        if trigger_id is ComponentIds.UPDATE_CONTESTS_BUTTON:
            start_contests_update(tab_name)
            return 0, show_panel(), False, False, no_update, True

        if trigger_id is ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG:
            return 0, hide_panel(), True, False, no_update, False

        status = contest_update_status.snapshot()
        if status.completed:
            return status.progress, show_panel(), True, True, status.message, False
        if status.running:
            return status.progress, show_panel(), False, False, no_update, True

        return 0, hide_panel(), True, False, no_update, False

    @app.callback(Output(component_id=ComponentIds.ADMIN_PANEL.value, component_property='style'),
                  State(ComponentIds.PASSWORD_INPUT.value, 'value'),
                  Input(ComponentIds.PASSWORD_BUTTON.value, 'n_clicks'),
                  prevent_initial_call=True)
    def show_admin_panel(password, *args, **kwargs):
        if password == open('getpass.txt').read():
            return show_panel()
        return hide_panel()

    @app.callback(Output(component_id=ComponentIds.ADD_STUDENT_PANEL.value, component_property='style'),
                  Output(component_id=ComponentIds.REMOVE_STUDENT_PANEL.value, component_property='style'),
                  [Input(ComponentIds.TABS.value, 'value')],
                  prevent_initial_call=True)
    def show_city_dependend_functionality(tab_name):
        style = hide_panel() if tab_name == "область" else show_panel()

        return style, style

    @app.callback(Output(component_id=ComponentIds.ADD_STUDENT_BUTTON.value, component_property='disabled'),
                  [Input(component_id=ComponentIds.NICK_INPUT.value, component_property='value')])
    def show_add_button(nick_name):
        return not nick_name

    @app.callback(Output(component_id=ComponentIds.REMOVE_STUDENT_BUTTON.value, component_property='disabled'),
                  [Input(component_id=ComponentIds.REMOVE_NICK_INPUT.value, component_property='value')])
    def show_remove_button(nick_name):
        return not nick_name

    @app.callback(Output(ComponentIds.TAB_CONTENT.value, 'children'),
                  Input(ComponentIds.TABS.value, 'value'),
                  Input(ComponentIds.SORT_MENU.value, 'value'),
                  State(ComponentIds.NICK_INPUT.value, 'value'),
                  State(ComponentIds.FIO_INPUT.value, 'value'),
                  State(ComponentIds.GRADE_INPUT.value, 'value'),
                  State(ComponentIds.SCHOOL_INPUT.value, 'value'),
                  State(ComponentIds.REMOVE_NICK_INPUT.value, 'value'),
                  Input(ComponentIds.ADD_STUDENT_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.REMOVE_STUDENT_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.VIEW_SCHOOL_ATTRIBUTES_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.VIEW_LAST_ROUND_ATTRIBUTES_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.GRADES_UP_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.GRADES_DOWN_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.REMOVE_GRADUATED_BUTTON.value, 'n_clicks'),
                  Input(ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, 'submit_n_clicks'),
                  Input(ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value, 'cancel_n_clicks'))
    def process_tab_operations(tab_name, sort_kind, nick_name, fio, grade, school_name, remove_nick_name,
                               *args, **kwargs):
        if ctx.triggered_id:
            trigger_id = ComponentIds(ctx.triggered_id)
            if trigger_id is ComponentIds.ADD_STUDENT_BUTTON:
                add_student(tab_name, nick_name, fio, grade, school_name)
            elif trigger_id is ComponentIds.REMOVE_STUDENT_BUTTON:
                remove_student(tab_name, remove_nick_name)
            elif trigger_id is ComponentIds.VIEW_SCHOOL_ATTRIBUTES_BUTTON:
                change_school_view()
            elif trigger_id is ComponentIds.VIEW_LAST_ROUND_ATTRIBUTES_BUTTON:
                change_last_round_view()
            elif trigger_id is ComponentIds.GRADES_UP_BUTTON:
                to_next_grade()
            elif trigger_id is ComponentIds.GRADES_DOWN_BUTTON:
                to_previous_grade()
            elif trigger_id is ComponentIds.REMOVE_GRADUATED_BUTTON:
                remove_graduated_students(tab_name)

        return create_students_table(db_client=db_client, current_tab=tab_name, sort_kind=sort_kind)


def add_student(tab_name, nick_name, fio, grade, school_name):
    user_info = codeforces_client.get_user_info(nick_name)
    students = [db_client.add_student(tab_name, nick_name, fio, grade, school_name, user_info)]

    update_result = codeforces_client.get_users_contests(students)
    db_client.update_users_contests(update_result.contests, students)


def remove_student(tab_name, nick_name):
    db_client.remove_student(tab_name, nick_name)


def change_school_view():
    Student.view_school_attributes = not Student.view_school_attributes


def change_last_round_view():
    Student.view_last_round_attributes = not Student.view_last_round_attributes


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
