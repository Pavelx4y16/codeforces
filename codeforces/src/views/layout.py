from dash import html, dcc
from flask import has_request_context, request

from codeforces.src.database.data_classes import SortFields
from codeforces.src.utils.dash_utils import ComponentIds
from codeforces.src.utils.url_state import ViewUrlState
from codeforces.src.utils.version import get_version_info
from codeforces.src.views.admin_panel import create_admin_panel

version_info = get_version_info()


def create_layout():
    search = request.query_string.decode() if has_request_context() else ""
    region, sort = ViewUrlState.parse(search)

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
            html.Div(children=[html.Button('Показать название последнего раунда',
                                           id=ComponentIds.VIEW_LAST_ROUND_ATTRIBUTES_BUTTON.value,
                                           className='SbuttonStyle')
            ], className='insider'),
            html.Div(children=[
                dcc.RadioItems(
                    id=ComponentIds.SORT_MENU.value,
                    options=[
                        {'label': 'Сортировать по рейтингу', 'value': SortFields.RATING.value},
                        {'label': 'Сортировать по ФИО', 'value': SortFields.FIO.value},
                        {'label': 'Сортировать по классу', 'value': SortFields.GRADE.value},
                        {'label': 'Сортировать по дате последнего участия', 'value': SortFields.DATE.value},
                        {'label': 'Сортировать по количеству раундов', 'value': SortFields.ROUNDS_NUMBER.value}
                    ],
                    value=sort
                )
            ]),
            html.Div(children=[
                html.Button('Показать учебные заведения', id=ComponentIds.VIEW_SCHOOL_ATTRIBUTES_BUTTON.value, className='SbuttonStyle')
            ], className='insider'),
            html.Div(children=[
                html.Div(dcc.Input(id=ComponentIds.PASSWORD_INPUT.value, type='text', placeholder="Ключ(для админа)".format('text')),
                         className="inputStyle"),
                html.Button('Ввод', id=ComponentIds.PASSWORD_BUTTON.value, className='buttonStyle')
            ], className='insider')
        ], className='style1'),
        create_admin_panel(visible=False),
        html.Div(
            children=[
                html.Div(id=ComponentIds.TAB_CONTENT.value)
            ],
            className='divStyle'),
        html.Footer(
            f'Version: {version_info.revision} ({version_info.commit_date})',
            className='versionInfo'
        )],
        id=ComponentIds.LAYOUT.value)


layout = create_layout
