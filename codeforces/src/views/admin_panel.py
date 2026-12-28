from dash import html, dcc
from codeforces.src.utils.daq_utils import GraduatedBar

from codeforces.src.utils.dash_utils import show_panel, hide_panel, ComponentIds
from codeforces.src.utils.utils import Delays


def _create_dialog(dialog_id, title, message_id, buttons, initial_message=""):
    return html.Div(
        id=dialog_id,
        className="appDialogOverlay",
        style=hide_panel(),
        children=html.Div(
            className="appDialog",
            role="dialog",
            children=[
                html.Div(title, className="appDialogTitle"),
                html.Div(initial_message, id=message_id, className="appDialogMessage"),
                html.Div(buttons, className="appDialogActions"),
            ],
        ),
    )


def _create_update_contests_dialog():
    return _create_dialog(
        ComponentIds.UPDATE_CONTESTS_CONFIRM_DIALOG.value,
        "Результат обновления",
        ComponentIds.UPDATE_CONTESTS_CONFIRM_MESSAGE.value,
        [html.Button("Закрыть", id=ComponentIds.UPDATE_CONTESTS_CONFIRM_SUBMIT.value,
                      className="appDialogPrimaryButton")],
    )


def _create_delete_confirmation_dialog():
    return _create_dialog(
        ComponentIds.DELETE_CONFIRM_DIALOG.value,
        "Внимание!",
        ComponentIds.DELETE_CONFIRM_MESSAGE.value,
        [
            html.Button("Отмена", id=ComponentIds.DELETE_CONFIRM_CANCEL.value,
                        className="appDialogSecondaryButton"),
            html.Button("Удалить", id=ComponentIds.DELETE_CONFIRM_SUBMIT.value,
                        className="appDialogDangerButton"),
        ],
    )


def _create_error_dialog():
    return _create_dialog(
        ComponentIds.ERROR_DIALOG.value,
        "Проверьте правильность данных",
        ComponentIds.ERROR_DIALOG_MESSAGE.value,
        [html.Button("Закрыть", id=ComponentIds.ERROR_DIALOG_CLOSE.value,
                      className="appDialogPrimaryButton")],
    )


def create_admin_controls_panel():
    return html.Div(children=[
        html.Div('Административные действия', className='adminControlBlockTitle'),
        html.Div(children=[
            html.Button('Обновить раунды', id=ComponentIds.UPDATE_CONTESTS_BUTTON.value,
                        className='buttonStyle adminActionButton adminActionButtonSuccess'),
            html.Button('+ класс', id=ComponentIds.GRADES_UP_BUTTON.value,
                        className='SbuttonStyle adminActionButton adminActionButtonSecondary'),
            html.Button('- класс', id=ComponentIds.GRADES_DOWN_BUTTON.value,
                        className='SbuttonStyle adminActionButton adminActionButtonSecondary'),
            html.Button('Удалить выпускников', id=ComponentIds.REMOVE_GRADUATED_BUTTON.value,
                        className='SbuttonStyle adminActionButton adminActionButtonDanger'),
            html.Div(id='container-button-timestamp'),
            GraduatedBar(id=ComponentIds.UPDATE_CONTESTS_PROGRESS_BAR.value,
                         label="Updating Contests...",
                         showCurrentValue=True,
                         min=0, max=100, value=0,
                         style=hide_panel()),
            dcc.Interval(ComponentIds.UPDATE_CONTESTS_INTERVAL.value,
                         interval=(Delays.CODE_FORCES.value+1)*1000, disabled=True)
        ], className='adminControlContent'),
    ], className='adminControlBlock')


def create_admin_panel(visible=True):
    return html.Div(id=ComponentIds.ADMIN_PANEL.value,
                    children=[dcc.Store(id=ComponentIds.EDIT_TARGET.value),
                              dcc.Store(id=ComponentIds.NEW_STUDENT_TARGET.value),
                              dcc.Store(id=ComponentIds.DELETE_TARGET.value),
                              _create_update_contests_dialog(),
                              _create_delete_confirmation_dialog(),
                              _create_error_dialog(),
                              create_admin_controls_panel()],
                    style=show_panel() if visible else hide_panel())
