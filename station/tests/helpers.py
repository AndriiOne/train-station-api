from datetime import datetime, timezone

from station.models import Station, Route, TrainType, Train, Journey


def sample_station(**params):
    defaults = {
        "name": "Lviv",
        "latitude": 49.8394,
        "longitude": 23.9944,
    }
    defaults.update(params)

    return Station.objects.create(**defaults)


def sample_route(**params):
    defaults = {
        "source": sample_station(name="Lviv"),
        "destination": sample_station(name="Kyiv"),
        "distance": 540,
    }
    defaults.update(params)

    return Route.objects.create(**defaults)


def sample_train(**params):
    defaults = {
        "name": f"Train {Train.objects.count() + 1}",
        "cargo_num": 5,
        "places_in_cargo": 30,
        "train_type": TrainType.objects.create(name="Intercity"),
    }
    defaults.update(params)

    return Train.objects.create(**defaults)


def sample_journey(**params):
    defaults = {
        "route": sample_route(),
        "train": sample_train(),
        "departure_time": datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
        "arrival_time": datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc),
    }
    defaults.update(params)

    return Journey.objects.create(**defaults)
