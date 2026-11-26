import json
from dataclasses import asdict

from .catalog import Catalog
from .errors import (
    CorruptedFileError,
    DuplicateIdError,
    InvalidEntityError,
    UnsupportedVersionError,
)
from .models import Route


def save_catalog(catalog: Catalog, path: str) -> None:
    data = {'format_version': 2, 'items': []}

    for route in catalog:
        data['items'].append(asdict(route))

    with open(path, 'w', encoding = 'utf-8') as file:
        json.dump(data, file, ensure_ascii = False, indent = 4)

def load_catalog(catalog: Catalog, path: str) -> None:
    try:
        with open(path, 'r', encoding = 'utf-8') as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as e:
        raise CorruptedFileError("ошибка при чтении json-файла") from e

    if not type(data) is dict or not all(key in data for key in ('format_version', 'items')):
        raise CorruptedFileError("некорректный формат json-файла")

    if not type(data['format_version']) is int:
        raise CorruptedFileError("некорректное значение версии")

    if data['format_version'] not in (1, 2):
        raise UnsupportedVersionError('неподдерживаемая версия файла')

    if type(data['items']) is not list:
        raise CorruptedFileError("предметы должны передаваться в формате списка")

    if data['format_version'] == 1:
        _migrate_v1_to_v2(data)

    if data['format_version'] == 2:
        for element in data['items']:
            if type(element) is not dict or 'is_active' not in element:
                raise CorruptedFileError('поле "is_active" должно присутствовать в файле второй версии')

    _temp_catalog = Catalog()

    for item in data['items']:
        try:
            _temp_catalog.add(Route(**item))
            
        except (TypeError, OverflowError, DuplicateIdError, InvalidEntityError) as e:
            raise CorruptedFileError(f"некорректный маршрут: {e}") from e

    catalog._replace_from(_temp_catalog)

def _migrate_v1_to_v2(data: dict) -> None:
    for element in data['items']:
        if type(element) is not dict:
            raise CorruptedFileError('каждый элемент поля "items" в файле обязан быть словарем')

        element['is_active'] = True
    data['format_version'] = 2