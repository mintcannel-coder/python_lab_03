import pytest

from catalog.errors import CatalogError, DuplicateIdError


def test_initial_version(catalog, routes):
    assert list(catalog.get_version(0)) == []
    catalog.add(routes[0])
    assert list(catalog.get_version(0)) == []
    assert list(catalog.get_version(1)) == [routes[0]]


def test_replay_add_remove_undo(catalog, routes):
    a, b, c, _ = routes
    catalog.add(a)
    catalog.add(b)
    catalog.add(c)
    catalog.remove(b.id)
    catalog.undo()
    catalog.undo()
    expected = [[], [a], [a, b], [a, b, c], [a, c], [a, b, c], [a, b]]
    for version, state in enumerate(expected):
        restored = catalog.get_version(version)
        assert list(restored) == state
        assert restored.find_by_category('bus') == [r for r in state if r.category == 'bus']
    assert list(catalog) == [a, b]


def test_transaction_versions(catalog, routes):
    a, b, c, d = routes
    catalog.add(a)
    with catalog.transaction():
        catalog.add(b)
        catalog.add(c)
        catalog.remove(a.id)
    assert len(catalog._versions) == 2
    assert list(catalog.get_version(1)) == [a]
    assert list(catalog.get_version(2)) == [b, c]
    with pytest.raises(DuplicateIdError):
        with catalog.transaction():
            catalog.add(d)
            catalog.add(d)
    assert len(catalog._versions) == 2
    assert list(catalog.get_version(2)) == [b, c]
    catalog.undo()
    assert list(catalog.get_version(3)) == [a, b, c]


@pytest.mark.parametrize('version', [-1, 4, 1.0, '1', True, None])
def test_invalid_version(populated, version):
    with pytest.raises(ValueError):
        populated.get_version(version)


def test_restored_catalog_can_evolve_independently(populated, routes):
    old = populated.get_version(2)
    with pytest.raises(CatalogError):
        old.undo()
    old.add(routes[3])
    assert list(old.get_version(2)) == list(routes[:2])
    assert list(old.get_version(3)) == [*routes[:2], routes[3]]
    assert list(populated.get_version(3)) == list(routes[:3])
    old.undo()
    assert list(old.get_version(4)) == list(routes[:2])
    populated.remove(routes[0].id)
    assert list(old) == list(routes[:2])
    assert list(populated) == list(routes[1:3])


def test_reconstruction_does_not_change_original_history(populated):
    before_history = populated._history.copy()
    before_versions = [group.copy() for group in populated._versions]
    populated.get_version(2)
    assert populated._history == before_history
    assert populated._versions == before_versions


def test_history_stores_changes_not_full_catalog(populated, routes):
    populated.remove(routes[0].id)
    populated.undo()
    assert [len(group) for group in populated._versions] == [1, 1, 1, 1, 1]
    for group in populated._versions:
        record = group[0]
        assert set(record) == {'operation', 'item', 'position'}
        assert any(record['item'] is route for route in routes)
