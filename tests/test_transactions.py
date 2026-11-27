import pytest

from catalog.errors import CatalogError, DuplicateIdError


def test_commit_and_repeated_transaction(populated, routes):
    with populated.transaction() as current:
        assert current is populated
        current.remove(routes[0].id)
        current.add(routes[3])
    assert list(populated) == list(routes[1:])
    assert len(populated._versions) == 4
    assert len(populated._versions[-1]) == 2
    with populated.transaction():
        populated.add(routes[0])
    assert list(populated) == [*routes[1:], routes[0]]
    assert not populated._transaction_active


def test_rollback_preserves_state_and_history(populated, routes):
    view = populated.view()
    history_before = populated._history.copy()
    versions_before = populated._versions.copy()
    with pytest.raises(DuplicateIdError):
        with populated.transaction():
            populated.remove(routes[0].id)
            populated.add(routes[3])
            populated.add(routes[3])
    assert list(populated) == list(routes[:3])
    assert list(view.values()) == list(routes[:3])
    assert populated.find_by_category('bus') == list(routes[:2])
    assert populated.find_by_category('train') == []
    assert populated._history == history_before
    assert populated._versions == versions_before
    assert not populated._transaction_active
    populated.undo()
    assert list(populated) == list(routes[:2])


def test_rollback_on_arbitrary_exception(populated, routes):
    with pytest.raises(RuntimeError, match='test error'):
        with populated.transaction():
            populated.remove(routes[1].id)
            raise RuntimeError('test error')
    assert list(populated) == list(routes[:3])
    with populated.transaction():
        populated.add(routes[3])
    assert list(populated) == list(routes)


def test_empty_transaction(populated):
    before = len(populated._versions)
    with populated.transaction():
        pass
    assert len(populated._versions) == before
    assert not populated._transaction_active


def test_nested_transaction_rejected(populated, routes):
    with pytest.raises(CatalogError):
        with populated.transaction():
            populated.remove(routes[0].id)
            with populated.transaction():
                pass
    assert list(populated) == list(routes[:3])
    assert not populated._transaction_active


def test_undo_inside_transaction_rejected(populated, routes):
    with pytest.raises(CatalogError):
        with populated.transaction():
            populated.add(routes[3])
            populated.undo()
    assert list(populated) == list(routes[:3])


def test_undo_after_commit_cancels_last_operation(populated, routes):
    with populated.transaction():
        populated.add(routes[3])
        populated.remove(routes[0].id)
    populated.undo()
    assert list(populated) == list(routes)
    populated.undo()
    assert list(populated) == list(routes[:3])
