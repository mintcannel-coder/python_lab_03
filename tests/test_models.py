from dataclasses import FrozenInstanceError, is_dataclass, replace

import pytest

from catalog.errors import InvalidEntityError
from catalog.models import Route


def test_valid_route(routes):
    route = routes[0]
    assert is_dataclass(route)
    assert route.id == 'bus-1'
    assert route.distance_km == 12.5
    assert route.is_active is True
    assert routes[1].is_active is False
    assert routes[3].distance_km == 42


@pytest.mark.parametrize('field', ['id', 'name', 'category', 'start', 'destination'])
@pytest.mark.parametrize('value', ['', '   ', None, 123])
def test_invalid_string_fields(routes, field, value):
    with pytest.raises(InvalidEntityError):
        replace(routes[0], **{field: value})


@pytest.mark.parametrize('year', [0, -1, 2020.5, '2020', True, None])
def test_invalid_year(routes, year):
    with pytest.raises(InvalidEntityError):
        replace(routes[0], year=year)


@pytest.mark.parametrize('distance', [0, -1, '12.5', True, None, float('inf'), float('-inf'), float('nan')])
def test_invalid_distance(routes, distance):
    with pytest.raises(InvalidEntityError):
        replace(routes[0], distance_km=distance)


@pytest.mark.parametrize('active', [0, 1, 'true', None])
def test_invalid_active(routes, active):
    with pytest.raises(InvalidEntityError):
        replace(routes[0], is_active=active)


def test_route_is_immutable(routes):
    with pytest.raises(FrozenInstanceError):
        routes[0].name = 'Новое название'
