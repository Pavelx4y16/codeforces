from enum import Enum


def hide_panel():
    return {'display': 'none'}


def show_panel():
    return None


class ComponentIds(Enum):
    LAYOUT = "layout"
    URL = "url"
    TABS = "cities_tabs"
    TAB_CONTENT = "tab_content"
    UPDATE_CONTESTS_BUTTON = "update_student_contests"
    UPDATE_CONTESTS_PROGRESS_BAR = "update_student_contests_progress_bar"
    UPDATE_CONTESTS_CONFIRM_DIALOG = "update_student_contests_confirm_dialog"
    UPDATE_CONTESTS_CONFIRM_MESSAGE = "update_student_contests_confirm_message"
    UPDATE_CONTESTS_CONFIRM_SUBMIT = "update_student_contests_confirm_submit"
    UPDATE_CONTESTS_INTERVAL = "update_student_contests_interval"
    GRADES_UP_BUTTON = "grades_up"
    GRADES_DOWN_BUTTON = "grades_down"
    REMOVE_GRADUATED_BUTTON = "remove_graduated_students"
    ADMIN_PANEL = "admin-panel"
    VERSION_INFO = "version-info"
    WINTER_LAYOUT_SWITCHER = "winter-layout-switcher"
    SNOW_OVERLAY = "snow-overlay"
    PASSWORD_INPUT = "password_input"
    PASSWORD_BUTTON = "password_button"
    SORT_MENU = "sort_menu"
    SORT_ORDER_MENU = "sort_order_menu"
    ADDITIONAL_FIELDS_VISIBILITY = "additional_fields_visibility"
    EDIT_TARGET = "edit_student_target"
    EDIT_STUDENT_BUTTON = "edit_student"
    INLINE_SAVE_STUDENT_BUTTON = "inline_save_student"
    INLINE_CANCEL_STUDENT_BUTTON = "inline_cancel_student"
    INLINE_REMOVE_STUDENT_BUTTON = "inline_remove_student"
    INLINE_NICK_NAME_INPUT = "inline_nick_name"
    INLINE_LAST_NAME_INPUT = "inline_last_name"
    INLINE_FIRST_NAME_INPUT = "inline_first_name"
    INLINE_GRADE_INPUT = "inline_grade"
    INLINE_SCHOOL_INPUT = "inline_school"
    INLINE_DL_ID_INPUT = "inline_dl_id"
    DELETE_TARGET = "delete_student_target"
    DELETE_CONFIRM_DIALOG = "delete_student_confirm_dialog"
    DELETE_CONFIRM_MESSAGE = "delete_student_confirm_message"
    DELETE_CONFIRM_SUBMIT = "delete_student_confirm_submit"
    DELETE_CONFIRM_CANCEL = "delete_student_confirm_cancel"
    ERROR_DIALOG = "student_operation_error_dialog"
    ERROR_DIALOG_MESSAGE = "student_operation_error_message"
    ERROR_DIALOG_CLOSE = "student_operation_error_close"
    INLINE_ADD_STUDENT_BUTTON = "inline_add_student"
    INLINE_SAVE_NEW_STUDENT_BUTTON = "inline_save_new_student"
    INLINE_CANCEL_NEW_STUDENT_BUTTON = "inline_cancel_new_student"
    INLINE_NEW_NICK_INPUT = "inline_new_nick"
    INLINE_NEW_LAST_NAME_INPUT = "inline_new_last_name"
    INLINE_NEW_FIRST_NAME_INPUT = "inline_new_first_name"
    INLINE_NEW_GRADE_INPUT = "inline_new_grade"
    INLINE_NEW_SCHOOL_INPUT = "inline_new_school"
    INLINE_NEW_DL_ID_INPUT = "inline_new_dl_id"
    NEW_STUDENT_TARGET = "new_student_target"


class VisibleFields(Enum):
    DL_ID = "dl_id"
    NICK_NAME = "nick_name"
    LAST_ROUND = "last_round"
    SCHOOL_NAME = "school_name"
    GRADE = "grade"


class SortOrder(Enum):
    ASCENDING = "asc"
    DESCENDING = "desc"
