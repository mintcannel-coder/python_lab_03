from __future__ import annotations

from types import MappingProxyType

from .errors import DuplicateIdError, InvalidEntityError, ItemNotFoundError
from .models import Route


class Catalog:
    def __init__(self):
        self._items: dict[str, Route] = {}
        self._categories: dict[str, dict[str, Route]] = {}
        self._history: list[dict] = []

    def add(self, item: Route) -> None:
        if not isinstance(item, Route):
            raise InvalidEntityError("неверный тип данных")

        if item.id in self._items:
            raise DuplicateIdError("объект с таким ID уже существует")

        self._items[item.id] = item
        self._categories.setdefault(item.category, {})
        self._categories[item.category][item.id] = item
        self._history.append({'operation': 'add', 'item': item, 'position': len(self._items) - 1})

    def get(self, item_id: str) -> Route:
        try:
            return_val = self._items[item_id]

        except KeyError as e:
            raise ItemNotFoundError("объекта с таким ID не существует") from e

        return return_val

    def remove(self, item_id: str) -> Route:
        try:
            item = self._items[item_id]

        except KeyError as e:
            raise ItemNotFoundError("объекта с таким ID не существует") from e

        position = list(self._items).index(item_id)

        self._categories[item.category].pop(item_id)

        if not self._categories[item.category]:
            del self._categories[item.category]

        item = self._items.pop(item_id)
        self._history.append({'operation': 'remove', 'item': item, 'position': position})

        return item

    def __len__(self) -> int:
        return len(self._items)

    def find_by_category(self, category: str) -> list[Route]:
        return list(self._categories.get(category, {}).values())

    def find_by_name(self, query: str) -> list[Route]:
        return [item for item in self._items.values() if query.casefold() in item.name.casefold()]

    def __iter__(self):
        yield from self._items.values()

    def __contains__(self, item_id: str) -> bool:
        return item_id in self._items

    def view(self):
        return MappingProxyType(self._items)

    def _replace_from(self, other: Catalog) -> None:
        if self is other:
            return
        
        _categories_copy = {category: other._categories[category].copy() for category in other._categories}

        self._items.clear()
        self._items.update(other._items)

        self._categories.clear()
        self._categories.update(_categories_copy)