import json
from dataclasses import asdict

from .catalog import Catalog, Route
from .errors import (
    CorruptedFileError,
    DuplicateIdError,
    InvalidEntityError,
    UnsupportedVersionError,
)


def save_catalog(catalog: Catalog, path: str) -> None:
    data = {'format_version': 1, 'items': []}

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

    if not data['format_version'] == 1:
        raise UnsupportedVersionError('неподдерживаемая версия файла')

    if type(data['items']) is not list:
        raise CorruptedFileError("предметы должны передаваться в формате списка")

    _temp_catalog = Catalog()

    for item in data['items']:
        try:
            _temp_catalog.add(Route(**item))
            
        except (TypeError, OverflowError, DuplicateIdError, InvalidEntityError) as e:
            raise CorruptedFileError(f"некорректный маршрут: {e}") from e

    catalog._replace_from(_temp_catalog)

    

            