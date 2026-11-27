from dataclasses import replace

import pytest

from catalog.errors import (
    CatalogError, CorruptedFileError, DuplicateIdError, InvalidEntityError,
    ItemNotFoundError, UnsupportedVersionError,
)


def test_error_hierarchy():
    for error in (CorruptedFileError, DuplicateIdError, InvalidEntityError,
                  ItemNotFoundError, UnsupportedVersionError):
        assert issubclass(error, CatalogError)


def test_empty_catalog(catalog):
    assert len(catalog) == 0
    assert list(catalog) == []
    assert 'unknown' not in catalog
    assert catalog.find_by_name('anything') == []
    assert catalog.find_by_category('bus') == []


def test_add_get_remove(catalog, routes):
    route = routes[0]
    assert catalog.add(route) is None
    assert len(catalog) == 1
    assert route.id in catalog
    assert catalog.get(route.id) == route
    assert catalog.remove(route.id) == route
    assert len(catalog) == 0
    assert route.id not in catalog


def test_duplicate_id(populated, routes):
    with pytest.raises(DuplicateIdError):
        populated.add(replace(routes[0], name='Другое название'))
    assert list(populated) == list(routes[:3])
    assert populated.find_by_category('bus') == list(routes[:2])


def test_invalid_entity(catalog):
    with pytest.raises(InvalidEntityError):
        catalog.add({'id': 'fake'})
    assert len(catalog) == 0


@pytest.mark.parametrize('method', ['get', 'remove'])
def test_missing_id(populated, routes, method):
    with pytest.raises(ItemNotFoundError):
        getattr(populated, method)('missing')
    assert list(populated) == list(routes[:3])


def test_find_by_name(populated, routes):
    assert populated.find_by_name('цЕНТР') == [routes[0], routes[2]]
    assert populated.find_by_name('сЕвЕр') == [routes[1]]
    assert populated.find_by_name('несуществующий') == []


def test_category_index(populated, routes):
    assert populated.find_by_category('bus') == list(routes[:2])
    assert populated.find_by_category('tram') == [routes[2]]
    populated.remove(routes[0].id)
    assert populated.find_by_category('bus') == [routes[1]]
    populated.remove(routes[1].id)
    assert populated.find_by_category('bus') == []
    assert 'bus' not in populated._categories
    populated.add(routes[0])
    assert populated.find_by_category('bus') == [routes[0]]
    assert populated.find_by_category('tram') == [routes[2]]


def test_search_results_are_independent(populated, routes):
    populated.find_by_category('bus').clear()
    populated.find_by_name('центр').append(routes[3])
    assert populated.find_by_category('bus') == list(routes[:2])
    assert populated.find_by_name('центр') == [routes[0], routes[2]]
    assert list(populated) == list(routes[:3])


def test_iteration_order(populated, routes):
    assert list(populated) == list(routes[:3])
    populated.remove(routes[0].id)
    populated.add(routes[0])
    assert list(populated) == [routes[1], routes[2], routes[0]]
    assert list(populated) == [routes[1], routes[2], routes[0]]


def test_read_only_live_view(catalog, routes):
    view = catalog.view()
    catalog.add(routes[0])
    assert view[routes[0].id] == routes[0]
    with pytest.raises(TypeError):
        view[routes[1].id] = routes[1]
    with pytest.raises(TypeError):
        del view[routes[0].id]
    catalog.remove(routes[0].id)
    assert dict(view) == {}
