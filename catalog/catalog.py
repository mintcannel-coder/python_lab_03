from __future__ import annotations

from types import MappingProxyType

from .errors import CatalogError, DuplicateIdError, InvalidEntityError, ItemNotFoundError
from .models import Route


class Catalog:
    def __init__(self):
        self._items: dict[str, Route] = {}
        self._categories: dict[str, dict[str, Route]] = {}
        self._history: list[dict] = []
        self._versions: list[list[dict]] = []
        self._transaction_active: bool = False

    def _add(self, item: Route) -> None:
        if type(item) is not Route:
            raise InvalidEntityError("неверный тип данных")
        
        if item.id in self._items:
            raise DuplicateIdError("объект с таким ID уже существует")

        self._items[item.id] = item
        self._categories.setdefault(item.category, {})
        self._categories[item.category][item.id] = item

    def add(self, item: Route) -> None:
        self._add(item)
        self._record('add', item, len(self._items) - 1)

    def get(self, item_id: str) -> Route:
        try:
            return_val = self._items[item_id]

        except KeyError as e:
            raise ItemNotFoundError("объекта с таким ID не существует") from e

        return return_val

    def _remove(self, item_id: str) -> list:
        try:
            item = self._items[item_id]

        except KeyError as e:
            raise ItemNotFoundError("объекта с таким ID не существует") from e

        position = list(self._items).index(item_id)

        self._categories[item.category].pop(item_id)

        if not self._categories[item.category]:
            del self._categories[item.category]

        item = self._items.pop(item_id)
        return [item, position]

    def remove(self, item_id: str) -> Route:
        item_and_pos = self._remove(item_id)
        item = item_and_pos[0]
        position = item_and_pos[1]
        self._record('remove', item, position)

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

        if self._transaction_active:
            raise CatalogError("нельзя загружать каталог во время активной транзакции")
        
        _categories_copy = {category: other._categories[category].copy() for category in other._categories}

        records: list[dict] = []

        for position, item in reversed(list(enumerate(self._items.values()))):
            records.append({'operation': 'remove', 'item': item, 'position': position})

        for position, item in enumerate(other._items.values()):
            records.append({'operation': 'add', 'item': item, 'position': position})

        self._items.clear()
        self._items.update(other._items)

        self._categories.clear()
        self._categories.update(_categories_copy)

        self._history.clear()

        if records:
            self._versions.append(records)

    def _restore_at(self, item: Route, position: int) -> None:
        if type(item) is not Route:
            raise InvalidEntityError("передаваемый объект должен быть типа Route")

        if type(position) is not int:
            raise InvalidEntityError("позиция объекта в каталоге должна быть целым числом")

        if position < 0 or position > len(self._items):
            raise CatalogError("невалидный индекс вставляемого элемента")

        if item.id in self._items:
            raise DuplicateIdError("маршрут с таким ID уже существует")

        _insert_items_list = list(self._items.items())
        _insert_items_list.insert(position, (item.id, item))
        
        self._items.clear()
        self._items.update(_insert_items_list)

        self._categories.clear()

        for element in self._items.values():
            self._categories.setdefault(element.category, {})
            self._categories[element.category][element.id] = element

    def undo(self) -> None:
        if len(self._history) == 0:
            raise CatalogError("невозможно отменить действие: история действий пуста")

        if self._transaction_active:
            raise CatalogError("невозможно выполнить операцию во время активной транзакции")

        _undo_operation = self._undo_last()
        _reversed_undo_operation = {'operation': 'add' if _undo_operation['operation'] == 'remove' else 'remove',
                                    'item': _undo_operation['item'],
                                    'position': _undo_operation['position']}
        self._versions.append([_reversed_undo_operation])

    def _undo_last(self) -> dict:
        _last_record = self._history[-1]
        
        match _last_record['operation']:
            case 'add':
                self._remove(_last_record['item'].id)

            case 'remove':
                self._restore_at(_last_record['item'], _last_record['position'])

            case _:
                raise CatalogError("неизвестный тип операции")

        return self._history.pop()
    
    def transaction(self):
        return CatalogTransaction(self)

    def _record(self, operation: str, item: Route, position: int) -> None:
        if type(operation) is not str or operation not in ('add', 'remove'):
            raise InvalidEntityError("операция должна храниться в формате строки и быть одной из двух допустимых")

        if type(item) is not Route:
            raise InvalidEntityError("маршрут должна храниться в формате Route")

        if type(position) is not int or position < 0:
            raise InvalidEntityError("позиция должна храниться в формате целого числа >= 0")

        record = {'operation': operation, 'item': item, 'position': position}
        self._history.append(record)

        if not self._transaction_active:
            self._versions.append([record])

    def get_version(self, version: int) -> Catalog:
        ver_catalog = Catalog()

        if type(version) is not int or version < 0 or version > len(self._versions):
            raise ValueError("версия должна существовать")
        
        for curr_version in self._versions[:version]:
            for element in curr_version:
                operation = element['operation']
                item = element['item']

                match operation:
                    case 'add':
                        ver_catalog._restore_at(item, element['position'])

                    case 'remove':
                        ver_catalog._remove(item.id)

                    case _:
                        raise CatalogError("неизвестная операция")

        ver_catalog._versions = [[record.copy() for record in group] for group in self._versions[:version]]

        return ver_catalog
            
            
class CatalogTransaction:
    def __init__(self, catalog: Catalog):
        self._catalog = catalog
        
    def __enter__(self):
        if self._catalog._transaction_active:
            raise CatalogError("при вызове контекстного менеджера не должно быть активных транзакций")
        
        self._checkpoint_len = len(self._catalog._history)
        self._catalog._transaction_active = True

        return self._catalog
    
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type is not None:
                while len(self._catalog._history) > self._checkpoint_len:
                    self._catalog._undo_last()

            else:
                records = self._catalog._history[self._checkpoint_len:]

                if records:
                    self._catalog._versions.append(self._catalog._history[self._checkpoint_len:])

        finally:
            self._catalog._transaction_active = False

        return False