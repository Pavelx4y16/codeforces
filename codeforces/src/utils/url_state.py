from urllib.parse import parse_qs, urlencode

from codeforces.src.database.data_classes import SortFields
from codeforces.src.utils.dash_utils import SortOrder, VisibleFields


class ViewUrlState:
    """Convert the table view state to and from a shareable URL."""

    DEFAULT_REGION = "гомель"
    DEFAULT_SORT = SortFields.RATING.value
    DEFAULT_SORT_ORDER = SortOrder.DESCENDING.value
    SUPPORTED_VISIBLE_FIELDS = tuple(field.value for field in VisibleFields)
    DEFAULT_VISIBLE_FIELDS = (VisibleFields.GRADE.value,)

    _REGION_TO_SLUG = {
        "гомель": "gomel",
        "мозырь": "mozyr",
        "светлогорск": "svetlogorsk",
        "область": "oblast",
    }
    _SLUG_TO_REGION = {slug: region for region, slug in _REGION_TO_SLUG.items()}
    _SORT_VALUES = {sort_field.value for sort_field in SortFields}
    _SORT_ORDER_VALUES = {sort_order.value for sort_order in SortOrder}
    _SORT_DEFAULT_ORDERS = {
        SortFields.RATING.value: SortOrder.DESCENDING.value,
        SortFields.FIO.value: SortOrder.ASCENDING.value,
        SortFields.GRADE.value: SortOrder.DESCENDING.value,
        SortFields.DATE.value: SortOrder.DESCENDING.value,
        SortFields.ROUNDS_NUMBER.value: SortOrder.DESCENDING.value,
    }

    @classmethod
    def default_sort_order(cls, sort):
        return cls._SORT_DEFAULT_ORDERS.get(sort, cls.DEFAULT_SORT_ORDER)

    @classmethod
    def parse(cls, search):
        params = parse_qs((search or "").lstrip("?"), keep_blank_values=True)

        region_slug = params.get("region", [None])[0]
        region = cls._SLUG_TO_REGION.get(region_slug, cls.DEFAULT_REGION)

        sort = params.get("sort", [None])[0]
        if sort not in cls._SORT_VALUES:
            sort = cls.DEFAULT_SORT

        sort_order = params.get("order", [None])[0]
        if sort_order not in cls._SORT_ORDER_VALUES:
            sort_order = cls.default_sort_order(sort)

        visible_fields_param = params.get("fields", [None])[0]
        if visible_fields_param is None:
            visible_fields = list(cls.DEFAULT_VISIBLE_FIELDS)
        elif not visible_fields_param:
            visible_fields = []
        else:
            requested_fields = set(visible_fields_param.split(","))
            visible_fields = [field for field in cls.SUPPORTED_VISIBLE_FIELDS
                              if field in requested_fields]
            if not visible_fields:
                visible_fields = list(cls.DEFAULT_VISIBLE_FIELDS)

        return region, sort, sort_order, visible_fields

    @classmethod
    def build(cls, region, sort, sort_order=None, visible_fields=None):
        region_slug = cls._REGION_TO_SLUG.get(region, cls._REGION_TO_SLUG[cls.DEFAULT_REGION])
        if sort not in cls._SORT_VALUES:
            sort = cls.DEFAULT_SORT
        if sort_order not in cls._SORT_ORDER_VALUES:
            sort_order = cls.default_sort_order(sort)

        if visible_fields is None:
            visible_fields = cls.DEFAULT_VISIBLE_FIELDS
        elif isinstance(visible_fields, str):
            visible_fields = visible_fields.split(",")
        visible_fields = [field for field in cls.SUPPORTED_VISIBLE_FIELDS
                          if field in set(visible_fields)]

        return "?" + urlencode({
            "region": region_slug,
            "sort": sort,
            "order": sort_order,
            "fields": ",".join(visible_fields),
        })
