import csv
from copy import deepcopy
from pathlib import Path
from typing import Dict, List

from codeforces.src.database.data_classes import Student, StudentFields
from codeforces.src.database.serializer import Serializer
from codeforces.src.utils.singleton import Singleton
from codeforces.src.utils.str_utils import split_fio
from codeforces.src.utils.utils import validate_arguments, to_str, DEFAULTS, normalize_dl_id


@validate_arguments
class DbClient(Singleton):
    def __validate_init_arguments(self, url):
        assert isinstance(url, Path)
        assert url.is_dir()

    def __init__(self, url: Path):
        self.url = url
        self.cities = self._load_cities()

    @property
    def city_names(self):
        return self.cities.keys()

    @property
    def students(self) -> List[Student]:
        """Get all students for all cities"""
        all_students = []
        for students in self.cities.values():
            all_students += students

        return all_students

    def _update_db(self):
        HEADERS = list(deepcopy(Student.HEADERS))
        del HEADERS[StudentFields.CITY_NAME]

        for city_name, students in self.cities.items():
            with open(self.url / (city_name + ".csv"), mode='w', encoding="utf-8", newline='') as f:
                csv.writer(f).writerows([HEADERS] + students)

    def _load_cities(self, ignore_headers=True) -> Dict[str, List[Student]]:
        cities = dict()
        for file in self.url.iterdir():
            with open(file, mode='r', encoding="utf-8", newline='') as f:
                reader = csv.reader(f)
                if ignore_headers:
                    next(reader)
                students_info = (self._add_missing_fields(row, file.stem) for row in reader)
                cities[file.stem] = Serializer.deserialize(students_info)
        return cities

    @staticmethod
    def _add_missing_fields(row, city_name):
        row = list(row)
        missing_fields = len(StudentFields) - 1 - len(row)
        if missing_fields > 0:
            row += [""] * missing_fields
        return row[:1] + [city_name.capitalize()] + row[1:]

    def _save_city(self, city_name, students: List[Student]):
        self.cities[city_name] = students
        self._update_db()

    def remove_student(self, city_name, nick_name):
        students = [student for student in self.cities[city_name] if student.nick_name != nick_name]
        self._save_city(city_name, students)

    def has_student_with_dl_id(self, dl_id) -> bool:
        """Return whether a student with the supplied DL_ID is in the database."""
        dl_id = normalize_dl_id(dl_id)
        return bool(dl_id) and any(student.dl_id == dl_id for student in self.students)

    def update_student(self, city_name, nick_name, fio, grade, school_name, dl_id, new_nick_name=None):
        """Update editable student fields and persist the city database."""
        students = self.cities.get(city_name, [])
        student = next((item for item in students if item.nick_name == nick_name), None)
        if student is None:
            raise ValueError(f"student with nickname {nick_name} was not found")

        new_nick_name = nick_name if new_nick_name is None else str(new_nick_name).strip()
        if not new_nick_name:
            raise ValueError("nickname is required")
        if any(item is not student and item.nick_name == new_nick_name for item in self.students):
            raise ValueError(f"student with nickname {new_nick_name} already exists")

        dl_id = normalize_dl_id(dl_id)
        if not dl_id:
            raise ValueError("DL_ID is required and must contain exactly 6 digits")
        if any(item is not student and item.dl_id == dl_id for item in self.students):
            raise ValueError(f"student with DL_ID {dl_id} already exists")

        try:
            grade = int(grade)
        except (TypeError, ValueError):
            raise ValueError("grade must be an integer from 0 to 11")
        if not 0 <= grade <= 11:
            raise ValueError("grade must be an integer from 0 to 11")

        last_name, first_name = split_fio(fio)
        student.last_name = last_name or DEFAULTS['str']
        student.first_name = first_name or DEFAULTS['str']
        student.nick_name = new_nick_name
        student.grade = grade
        student.school_name = to_str(school_name)
        student.dl_id = dl_id
        self._update_db()
        return student

    def update_users_contests(self, users_contests_info, students: List[Student]):
        for student in students:
            if student.nick_name in users_contests_info:
                user_contests_info = users_contests_info[student.nick_name]
                if user_contests_info:
                    last_contest = user_contests_info[-1]
                    student.last_round = last_contest["contestName"]
                    student.date = to_str(last_contest["ratingUpdateTimeSeconds"])
                    student.rating = last_contest["newRating"]
                    student.rounds_number = len(user_contests_info)
        self._update_db()

    def _update_grade(self, number):
        for city_name, students in self.cities.items():
            for student in students:
                if student.grade:
                    student.grade += number
            self._save_city(city_name, students)  # Student's objects are references here --- not necessary to save them

    def to_next_grade(self):
        self._update_grade(1)

    def to_prev_grade(self):
        self._update_grade(-1)

    def _filter_out_graduated_students(self, students: List[Student]) -> List[Student]:
        return [student for student in students if student.grade <= 11]

    def remove_graduated_students(self, city_name=None):
        if city_name:
            return self._save_city(city_name, self._filter_out_graduated_students(self.cities[city_name]))

        for city_name, students in self.cities.items():
            self._save_city(city_name, self._filter_out_graduated_students(students))

    def add_student(self, city_name, nick_name, fio, grade, school_name, user_info, dl_id=None):
        # this 'if' statement could be removed, because corresponding button is disabled if empty 'nick_name'
        nick_name = str(nick_name or "").strip()
        if not nick_name:
            raise ValueError("nickname is required")
        if any(student.nick_name == nick_name for student in self.students):
            raise ValueError(f"student with nickname {nick_name} already exists")
        if not user_info:
            raise Exception(f"there is no user with such nick_name: {nick_name}")
        dl_id = normalize_dl_id(dl_id)
        if dl_id and self.has_student_with_dl_id(dl_id):
            raise ValueError(f"student with DL_ID {dl_id} already exists")

        student_info = [user_info.get('rating', DEFAULTS['int']), user_info.get('city') or city_name.capitalize()]

        last_name, first_name = split_fio(fio)
        student_info += [last_name or user_info.get('lastName', DEFAULTS['str']),
                         first_name or user_info.get('firstName', DEFAULTS['str']),
                         nick_name, grade, school_name or user_info.get('organization'), DEFAULTS['str'],
                         DEFAULTS['str'], DEFAULTS['int'], dl_id]

        new_student = Serializer.deserialize_one(student_info)
        self._save_city(city_name, self.cities[city_name] + [new_student])

        return new_student
