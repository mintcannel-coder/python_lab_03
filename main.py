from catalog.catalog import Catalog
from catalog.models import Route
from catalog.storage import load_catalog, save_catalog

catalog1 = Catalog()
catalog2 = Catalog()

catalog1.add(Route('bus-001', 'bus No1', 'bus', 2015, 'station1', 'station2', 12.5))

save_catalog(catalog1, 'data.json')
load_catalog(catalog2, 'data.json')

assert list(catalog1) == list(catalog2)
assert catalog1.find_by_category('bus') == catalog2.find_by_category('bus')

print('everything works boss!')