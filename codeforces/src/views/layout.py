from dash import html, dcc
from flask import has_request_context, request

from codeforces.src.database.data_classes import SortFields
from codeforces.src.utils.dash_utils import ComponentIds, SortOrder, VisibleFields
from codeforces.src.utils.dash_utils import hide_panel
from codeforces.src.utils.layout_settings import get_winter_layout_enabled
from codeforces.src.utils.url_state import ViewUrlState
from codeforces.src.utils.version import get_version_info
from codeforces.src.views.admin_panel import create_admin_panel

version_info = get_version_info()


def create_new_year_snow_overlay(enabled=True):
    return html.Div(
        children=[
            html.Div(className="snowLayer snowLayerNear"),
            html.Div(className="snowLayer snowLayerMiddle"),
            html.Div(className="snowLayer snowLayerFar"),
        ],
        id=ComponentIds.SNOW_OVERLAY.value,
        className="snowOverlay",
        style={} if enabled else hide_panel(),
        **{"aria-hidden": "true"},
    )


def create_layout():
    search = request.query_string.decode() if has_request_context() else ""
    region, sort, sort_order, visible_fields = ViewUrlState.parse(search)
    winter_enabled = get_winter_layout_enabled()

    return html.Div(children=[
        dcc.Location(id=ComponentIds.URL.value, refresh=False),
        html.Div(
            dcc.Tabs(id=ComponentIds.TABS.value, value=region, children=[
                dcc.Tab(label='Гомель', value='гомель', className="tabStyle"),
                dcc.Tab(label='Мозырь', value='мозырь', className="tabStyle"),
                dcc.Tab(label='Светлогорск', value='светлогорск', className="tabStyle"),
                dcc.Tab(label='Гомельская область', value='область', className="tabStyle")
        ], parent_className="tabzStyle", className="tabzConteiner")),
        html.Div(children=[
            html.Details(children=[
                html.Summary("Сортировка", className="controlMenuSummary"),
                html.Div(children=[
                    dcc.RadioItems(
                        id=ComponentIds.SORT_MENU.value,
                        options=[
                            {'label': 'Рейтинг', 'value': SortFields.RATING.value},
                            {'label': 'ФИО', 'value': SortFields.FIO.value},
                            {'label': 'Класс', 'value': SortFields.GRADE.value},
                            {'label': 'Дата последнего участия', 'value': SortFields.DATE.value},
                            {'label': 'Количество раундов', 'value': SortFields.ROUNDS_NUMBER.value}
                        ],
                        value=sort,
                        className="sortFieldChecklist",
                    ),
                    html.Div("Направление", className="sortDirectionTitle"),
                    dcc.RadioItems(
                        id=ComponentIds.SORT_ORDER_MENU.value,
                        options=[
                            {'label': 'По возрастанию', 'value': SortOrder.ASCENDING.value},
                            {'label': 'По убыванию', 'value': SortOrder.DESCENDING.value},
                        ],
                        value=sort_order,
                        className="sortDirectionChecklist",
                    ),
                ], className='sortControls'),
            ], className="controlMenuDetails"),
            html.Details(children=[
                html.Summary("Видимость дополнительных полей", className="controlMenuSummary"),
                html.Div(children=[
                    dcc.Checklist(
                        id=ComponentIds.ADDITIONAL_FIELDS_VISIBILITY.value,
                        options=[
                            {'label': 'DL_ID', 'value': VisibleFields.DL_ID.value},
                            {'label': 'Никнейм', 'value': VisibleFields.NICK_NAME.value},
                            {'label': 'Последний раунд', 'value': VisibleFields.LAST_ROUND.value},
                            {'label': 'Учебное заведение', 'value': VisibleFields.SCHOOL_NAME.value},
                            {'label': 'Класс', 'value': VisibleFields.GRADE.value},
                        ],
                        value=visible_fields,
                        className="additionalFieldsChecklist",
                    ),
                ], className='additionalFieldsVisibility'),
            ], className="controlMenuDetails"),
            html.Details(children=[
                html.Summary("Ключ для админа", className="controlMenuSummary"),
                html.Div(children=[
                    html.Div(dcc.Input(id=ComponentIds.PASSWORD_INPUT.value, type='text',
                                       placeholder="Ключ для админа"),
                             className="inputStyle"),
                    html.Button('Ввод', id=ComponentIds.PASSWORD_BUTTON.value,
                                className='buttonStyle neutralButton')
                ], className='insider')
            ], className="controlMenuDetails adminKeyDetails"),
            create_admin_panel(visible=False),
        ], className='style1'),
        html.Div(
            children=[
                html.Div(id=ComponentIds.TAB_CONTENT.value)
            ],
            className='divStyle'),
        dcc.Checklist(
            id=ComponentIds.WINTER_LAYOUT_SWITCHER.value,
            options=[{'label': 'Зимнее оформление', 'value': 'winter'}],
            value=['winter'] if winter_enabled else [],
            className='winterLayoutSwitcher',
            style=hide_panel(),
        ),
        html.Footer(
            f'Version: {version_info.revision} ({version_info.commit_date})',
            id=ComponentIds.VERSION_INFO.value,
            className='versionInfo',
            style=hide_panel(),
        ),
        create_new_year_snow_overlay(winter_enabled)],
        id=ComponentIds.LAYOUT.value,
        className="appLayout winterTheme" if winter_enabled else "appLayout")


layout = create_layout
