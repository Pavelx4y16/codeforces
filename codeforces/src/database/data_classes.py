from enum import unique, IntEnum, auto, Enum

from dash import html

from codeforces.src.utils.utils import validate_arguments, to_date_str, DEFAULTS, normalize_dl_id


@unique
class SortFields(Enum):
    RATING = "rating"
    FIO = "fio"
    GRADE = "grade"
    DATE = "date"
    ROUNDS_NUMBER = "rounds_number"


@unique
class StudentFields(IntEnum):
    RATING = 0
    CITY_NAME = auto()
    LAST_NAME = auto()
    FIRST_NAME = auto()
    NICK_NAME = auto()
    GRADE = auto()
    SCHOOL_NAME = auto()
    LAST_ROUND = auto()
    DATE = auto()
    ROUNDS_NUMBER = auto()
    DL_ID = auto()


@validate_arguments
class Student:
    _rating_color_scale = {3000: "black", 2400: "red", 2100: "orange", 1900: "purple",
                           1600: "blue", 1400: "cyan", 1200: "green", 0: "grey"}
    sort_map = {SortFields.RATING: lambda student: student.rating,
                SortFields.FIO: lambda student: student.last_name + student.first_name,
                SortFields.GRADE: lambda student: student.grade,
                SortFields.DATE: lambda student: student.date if student.date != DEFAULTS['str'] else "0" * 10,
                SortFields.ROUNDS_NUMBER: lambda student: student.rounds_number}
    HEADERS = ("Рейтинг", "Город", "Фамилия", "Имя", "Никнейм", "Класс", "Учебное заведение", "Последний раунд", "Дата",
               "Количество раундов", "DL_ID")
    view_nick_name = True
    view_dl_id = True
    view_grade_attributes = True
    view_school_attributes = True
    view_last_round_attributes = True  # make 'last_round' name visible
    view_city_name = False

    def __validate_init_arguments(self, rating, city_name, last_name, first_name, nick_name, grade, school_name,
                                  last_round, date, rounds_number, dl_id=""):
        def _validate_arguments_on_type(arguments, type_):
            assert all([argument is not None and isinstance(argument, type_) for argument in arguments])

        _validate_arguments_on_type([rating, grade, rounds_number], int)
        _validate_arguments_on_type([city_name, last_name, first_name, nick_name, school_name, last_round, date], str)
        assert isinstance(dl_id, str)
        assert not dl_id or len(dl_id) == 6 and dl_id.isascii() and dl_id.isdecimal()

    def __init__(self, rating: int, city_name: str, last_name: str, first_name: str, nick_name: str,
                 grade: int, school_name: str, last_round: str, date: str, rounds_number: int, dl_id: str = ""):
        self.rating = rating
        self._city_name = city_name
        self.last_name = last_name
        self.first_name = first_name
        self.nick_name = nick_name
        self.grade = grade
        self.school_name = school_name
        self.last_round = last_round
        self.date = date
        self.rounds_number = rounds_number
        self.dl_id = normalize_dl_id(dl_id)

    @property
    def city_name(self):
        return self._city_name

    @property
    def color(self):
        for rating, color in self._rating_color_scale.items():
            if self.rating >= rating:
                return color

    @property
    def attributes(self):
        return (attr for attr in self.__dict__ if not attr.startswith('_'))

    def __iter__(self):
        return (self.__dict__[attr] for attr in self.attributes)
    
    def __getitem__(self, key):
        return self.__dict__[key]

    def dict(self) -> dict:
        return {key: self[key] for key in self.attributes} | {"city": self.city_name}

    def display(self) -> dict:
        attributes = {
            StudentFields.DL_ID: html.A(
                self.dl_id,
                href=f"https://dl.gsu.by/report.asp?id={self.dl_id}"
            ) if self.dl_id else self.dl_id,
            StudentFields.RATING: self.rating,
        }
        if self.view_city_name:
            attributes[StudentFields.CITY_NAME] = self.city_name
        attributes[StudentFields.LAST_NAME] = html.A(self.last_name, href='https://codeforces.com/profile/' + self.nick_name, style={'color': self.color})
        attributes[StudentFields.FIRST_NAME] = html.A(self.first_name, href='https://codeforces.com/profile/' + self.nick_name, style={'color': self.color})

        if self.view_nick_name:
            attributes[StudentFields.NICK_NAME] = self.nick_name
        if self.view_grade_attributes:
            attributes[StudentFields.GRADE] = self.grade
        if self.view_school_attributes:
            attributes[StudentFields.SCHOOL_NAME] = self.school_name

        if self.view_last_round_attributes:
            attributes[StudentFields.LAST_ROUND] = self.last_round

        attributes[StudentFields.DATE] = to_date_str(self.date)
        attributes[StudentFields.ROUNDS_NUMBER] = self.rounds_number

        return attributes

    @staticmethod
    def display_headers():
        headers = [
            Student.HEADERS[StudentFields.DL_ID],
            Student.HEADERS[StudentFields.RATING],
        ]
        if Student.view_city_name:
            headers.append(Student.HEADERS[StudentFields.CITY_NAME])
        headers += [
            Student.HEADERS[StudentFields.LAST_NAME],
            Student.HEADERS[StudentFields.FIRST_NAME]
        ]
        if Student.view_nick_name:
            headers.append(Student.HEADERS[StudentFields.NICK_NAME])
        if Student.view_grade_attributes:
            headers.append(Student.HEADERS[StudentFields.GRADE])
        if Student.view_school_attributes:
            headers.append(Student.HEADERS[StudentFields.SCHOOL_NAME])
        if Student.view_last_round_attributes:
            headers.append(Student.HEADERS[StudentFields.LAST_ROUND])
        headers += [Student.HEADERS[StudentFields.DATE], Student.HEADERS[StudentFields.ROUNDS_NUMBER]]

        return headers

    def __str__(self):
        return ','.join(str(attr) for attr in self.__dict__.values())


if __name__ == "__main__":
    for attr in Student():
        print(attr)
