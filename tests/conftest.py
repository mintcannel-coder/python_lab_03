import pytest

from catalog.catalog import Catalog
from catalog.models import Route


@pytest.fixture
def routes():
    return (
        Route('bus-1', 'Автобус Центр', 'bus', 2015, 'A', 'B', 12.5),
        Route('bus-2', 'Автобус Север', 'bus', 2020, 'B', 'C', 8.0, False),
        Route('tram-1', 'Трамвай Центр', 'tram', 2005, 'C', 'D', 5.5),
        Route('train-1', 'Поезд Восток', 'train', 2022, 'D', 'E', 42),
    )


@pytest.fixture
def catalog():
    return Catalog()


@pytest.fixture
def populated(catalog, routes):
    for route in routes[:3]:
        catalog.add(route)
    return catalog
