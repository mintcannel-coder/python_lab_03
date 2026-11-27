import pytest

from catalog.errors import CatalogError, DuplicateIdError, InvalidEntityError, ItemNotFoundError


def test_undo_add(catalog, routes):
    view = catalog.view()
    catalog.add(routes[0])
    catalog.undo()
    assert len(catalog) == 0
    assert dict(view) == {}
    assert catalog.find_by_category('bus') == []


def test_undo_remove_restores_order_and_index(populated, routes):
    view = populated.view()
    populated.remove(routes[0].id)
    populated.undo()
    assert list(populated) == list(routes[:3])
    assert list(view.values()) == list(routes[:3])
    assert populated.find_by_category('bus') == list(routes[:2])
    assert populated.find_by_category('tram') == [routes[2]]


def test_undo_restores_deleted_category(populated, routes):
    populated.remove(routes[2].id)
    populated.undo()
    assert populated.find_by_category('tram') == [routes[2]]


def test_multiple_undo(populated, routes):
    populated.remove(routes[1].id)
    populated.undo()
    assert list(populated) == list(routes[:3])
    for remaining in (2, 1, 0):
        populated.undo()
        assert list(populated) == list(routes[:remaining])
    with pytest.raises(CatalogError):
        populated.undo()


def test_failed_operations_are_not_recorded(catalog, routes):
    catalog.add(routes[0])
    with pytest.raises(DuplicateIdError):
        catalog.add(routes[0])
    with pytest.raises(InvalidEntityError):
        catalog.add(None)
    with pytest.raises(ItemNotFoundError):
        catalog.remove('missing')
    assert len(catalog._versions) == 1
    catalog.undo()
    assert list(catalog) == []
    with pytest.raises(CatalogError):
        catalog.undo()
