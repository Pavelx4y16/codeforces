import enum
from datetime import datetime
from typing import Union

DEFAULTS = {'int': 0, 'str': "UNKNOWN"}
DL_ID_LENGTH = 6


def normalize_dl_id(value) -> str:
    """Return a canonical DL_ID or raise for a malformed non-empty value.

    Empty values are allowed while old student records are being migrated. A
    value entered for a new student must contain exactly six decimal digits.
    Keeping the value as a string also preserves a possible leading zero.
    """
    if value is None:
        return ""

    value = str(value).strip()
    if not value:
        return ""
    if len(value) != DL_ID_LENGTH or not value.isascii() or not value.isdecimal():
        raise ValueError(f"DL_ID must contain exactly {DL_ID_LENGTH} digits")
    return value


def validate_arguments(cls):
    orig_init = cls.__init__

    def dec_init(self, *args, **kwargs):
        validate = getattr(self, f"_{cls.__name__}__validate_init_arguments")
        validate(*args, **kwargs)
        orig_init(self, *args, **kwargs)

    cls.__init__ = dec_init

    return cls


def to_int(string: str) -> int:
    return int(float(string)) if isfloat(string) else DEFAULTS['int']


def to_str(value: Union[str, int]) -> str:
    return str(value).strip() or DEFAULTS['str']


def to_date_str(timestamp: str) -> str:
    timestamp = to_int(timestamp)
    return datetime.fromtimestamp(timestamp).strftime("%d.%m.%Y") if timestamp else DEFAULTS['str']


def isfloat(string: str) -> bool:
    try:
        float(string)
    except:
        return False

    return True


class Delays(enum.Enum):
    CODE_FORCES = 2
