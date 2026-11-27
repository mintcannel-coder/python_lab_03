import json
from dataclasses import asdict, replace

import pytest

from catalog.catalog import Catalog
from catalog.errors import CatalogError, CorruptedFileError, UnsupportedVersionError
from catalog.storage import load_catalog, save_catalog


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


def test_round_trip_json(tmp_path, populated, routes):
    path = tmp_path / 'catalog.json'
    save_catalog(populated, path)
    data = json.loads(path.read_text(encoding='utf-8'))
    assert data['format_version'] == 2
    assert data['items'] == [asdict(route) for route in routes[:3]]
    restored = Catalog()
    load_catalog(restored, path)
    assert list(restored) == list(populated)
    assert restored.get(routes[1].id).is_active is False
    assert restored.find_by_category('bus') == list(routes[:2])


def test_migration_v1_to_v2(tmp_path, catalog, routes):
    path = tmp_path / 'legacy.json'
    items = [asdict(route) for route in routes[:2]]
    for item in items:
        item.pop('is_active')
    write_json(path, {'format_version': 1, 'items': items})
    load_catalog(catalog, path)
    assert list(catalog) == [replace(route, is_active=True) for route in routes[:2]]
    save_catalog(catalog, path)
    saved = json.loads(path.read_text(encoding='utf-8'))
    assert saved['format_version'] == 2
    assert all(item['is_active'] is True for item in saved['items'])


@pytest.mark.parametrize('data', [None, [], {}, {'format_version': 2},
    {'items': []}, {'format_version': '2', 'items': []},
    {'format_version': True, 'items': []}, {'format_version': 2, 'items': {}},
    {'format_version': 2, 'items': [123]}, {'format_version': 1, 'items': [123]}])
def test_corrupted_structure(tmp_path, populated, routes, data):
    path = tmp_path / 'invalid.json'
    write_json(path, data)
    with pytest.raises(CorruptedFileError):
        load_catalog(populated, path)
    assert list(populated) == list(routes[:3])


@pytest.mark.parametrize('version', [0, 3, 99])
def test_unsupported_version(tmp_path, populated, routes, version):
    path = tmp_path / 'unsupported.json'
    write_json(path, {'format_version': version, 'items': []})
    with pytest.raises(UnsupportedVersionError):
        load_catalog(populated, path)
    assert list(populated) == list(routes[:3])


@pytest.mark.parametrize('content', [b'{"broken":', b'\xff', b''])
def test_corrupted_json(tmp_path, populated, routes, content):
    path = tmp_path / 'invalid.json'
    path.write_bytes(content)
    with pytest.raises(CorruptedFileError):
        load_catalog(populated, path)
    assert list(populated) == list(routes[:3])


def test_missing_file(tmp_path, populated, routes):
    with pytest.raises(CorruptedFileError):
        load_catalog(populated, tmp_path / 'missing.json')
    assert list(populated) == list(routes[:3])


@pytest.mark.parametrize('invalid_kind', ['missing_active', 'invalid_active', 'invalid_distance',
                                          'missing_name', 'extra_field', 'duplicate'])
def test_atomic_load_on_invalid_item(tmp_path, populated, routes, invalid_kind):
    first = asdict(routes[3])
    bad = asdict(routes[0])
    if invalid_kind == 'missing_active':
        bad.pop('is_active')
    elif invalid_kind == 'invalid_active':
        bad['is_active'] = 1
    elif invalid_kind == 'invalid_distance':
        bad['distance_km'] = -1
    elif invalid_kind == 'missing_name':
        bad.pop('name')
    elif invalid_kind == 'extra_field':
        bad['unexpected'] = 10
    elif invalid_kind == 'duplicate':
        bad = first.copy()
    path = tmp_path / 'invalid.json'
    write_json(path, {'format_version': 2, 'items': [first, bad]})
    view = populated.view()
    history = populated._history.copy()
    versions = populated._versions.copy()
    with pytest.raises(CorruptedFileError):
        load_catalog(populated, path)
    assert list(populated) == list(routes[:3])
    assert list(view.values()) == list(routes[:3])
    assert populated.find_by_category('bus') == list(routes[:2])
    assert populated.find_by_category('train') == []
    assert populated._history == history
    assert populated._versions == versions
    populated.undo()
    assert list(populated) == list(routes[:2])


def test_load_replaces_catalog_and_preserves_versions(tmp_path, populated, routes):
    path = tmp_path / 'replacement.json'
    changed = replace(routes[0], name='Новый маршрут', category='express')
    write_json(path, {'format_version': 2, 'items': [asdict(routes[3]), asdict(changed)]})
    view = populated.view()
    load_catalog(populated, path)
    assert list(populated) == [routes[3], changed]
    assert list(view.values()) == [routes[3], changed]
    assert populated.find_by_category('bus') == []
    assert populated.find_by_category('express') == [changed]
    assert list(populated.get_version(3)) == list(routes[:3])
    assert list(populated.get_version(4)) == [routes[3], changed]
    with pytest.raises(CatalogError):
        populated.undo()
    populated.add(routes[1])
    populated.undo()
    assert list(populated) == [routes[3], changed]
    assert list(populated.get_version(6)) == [routes[3], changed]


def test_load_empty_catalog(tmp_path, populated, routes):
    path = tmp_path / 'empty.json'
    save_catalog(Catalog(), path)
    load_catalog(populated, path)
    assert list(populated) == []
    assert populated.find_by_category('bus') == []
    assert list(populated.get_version(3)) == list(routes[:3])
    assert list(populated.get_version(4)) == []


def test_load_inside_transaction_rejected(tmp_path, populated, routes):
    path = tmp_path / 'valid.json'
    write_json(path, {'format_version': 2, 'items': [asdict(routes[3])]})
    with pytest.raises(CatalogError):
        with populated.transaction():
            populated.remove(routes[0].id)
            load_catalog(populated, path)
    assert list(populated) == list(routes[:3])
    assert len(populated._versions) == 3
