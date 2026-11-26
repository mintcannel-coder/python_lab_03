from dataclasses import dataclass
from math import isfinite

from .errors import InvalidEntityError


@dataclass(frozen=True)
class Route:
    id: str
    name: str
    category: str
    year: int
    start: str
    destination: str
    distance_km: float
    is_active: bool = True

    def __post_init__(self):
        string_values = {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'start': self.start,
            'destination': self.destination
        }

        for field, value in string_values.items():
            if not isinstance(value, str) or not value.strip():
                raise InvalidEntityError(f"некорректное поле: {field}")
        
        if not type(self.year) is int or self.year <= 0:
            raise InvalidEntityError("год должен быть целым положительным числом")
        
        if not type(self.distance_km) in (int, float) or not (self.distance_km > 0) or not isfinite(self.distance_km):
            raise InvalidEntityError("расстояние должно быть конечным положительным числом")

        if not type(self.is_active) is bool:
            raise InvalidEntityError("состояние должно быть true или false")

