from __future__ import annotations

import csv
import io
import json
import math
import random
from typing import Any, Callable

from pipeline.core.datatable import DataTable


def random_ints(n: int, low: int = 0, high: int = 100, seed: int | None = None) -> list[int]:
    if seed is not None:
        random.seed(seed)
    return [random.randint(low, high) for _ in range(n)]


def random_floats(n: int, low: float = 0.0, high: float = 1.0, seed: int | None = None) -> list[float]:
    if seed is not None:
        random.seed(seed)
    return [random.uniform(low, high) for _ in range(n)]


def random_strings(n: int, prefix: str = "val", seed: int | None = None) -> list[str]:
    if seed is not None:
        random.seed(seed)
    return [f"{prefix}_{i}" for i in range(n)]


def random_choices(n: int, choices: list[Any], seed: int | None = None) -> list[Any]:
    if seed is not None:
        random.seed(seed)
    return [random.choice(choices) for _ in range(n)]


def random_dates(n: int, start_year: int = 2020, end_year: int = 2025, seed: int | None = None) -> list[str]:
    if seed is not None:
        random.seed(seed)
    result: list[str] = []
    for _ in range(n):
        year = random.randint(start_year, end_year)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        result.append(f"{year:04d}-{month:02d}-{day:02d}")
    return result


def linear_series(n: int, slope: float = 1.0, intercept: float = 0.0, noise: float = 0.0, seed: int | None = None) -> list[float]:
    if seed is not None:
        random.seed(seed)
    return [slope * i + intercept + random.uniform(-noise, noise) for i in range(n)]


def sine_series(n: int, amplitude: float = 1.0, frequency: float = 0.1, phase: float = 0.0, noise: float = 0.0, seed: int | None = None) -> list[float]:
    if seed is not None:
        random.seed(seed)
    return [amplitude * math.sin(frequency * i + phase) + random.uniform(-noise, noise) for i in range(n)]


def generate_table(
    n: int,
    columns: dict[str, Callable[[int], list[Any]]],
    seed: int | None = None,
) -> DataTable:
    data: dict[str, list[Any]] = {}
    for col_name, generator in columns.items():
        data[col_name] = generator(n) if seed is None else generator(n, seed=seed)
        if seed is not None:
            seed += 1
    return DataTable(data=data)


def sample_sales_data(n: int = 100, seed: int = 42) -> DataTable:
    return generate_table(
        n,
        {
            "id": lambda n, seed=seed: random_ints(n, 1, 10000, seed=seed),
            "product": lambda n, seed=seed: random_choices(n, ["Widget", "Gadget", "Doohickey", "Thingamajig", "Whatsit"], seed=seed),
            "category": lambda n, seed=seed: random_choices(n, ["A", "B", "C"], seed=seed),
            "price": lambda n, seed=seed: [round(v, 2) for v in random_floats(n, 5.0, 500.0, seed=seed)],
            "quantity": lambda n, seed=seed: random_ints(n, 1, 50, seed=seed),
            "date": lambda n, seed=seed: random_dates(n, 2023, 2025, seed=seed),
            "region": lambda n, seed=seed: random_choices(n, ["North", "South", "East", "West", "Central"], seed=seed),
        },
        seed=seed,
    )


def sample_people_data(n: int = 100, seed: int = 42) -> DataTable:
    first_names = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
    cities = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "Austin"]
    return generate_table(
        n,
        {
            "first_name": lambda n, seed=seed: random_choices(n, first_names, seed=seed),
            "last_name": lambda n, seed=seed: random_choices(n, last_names, seed=seed),
            "age": lambda n, seed=seed: random_ints(n, 18, 80, seed=seed),
            "salary": lambda n, seed=seed: [round(v, 2) for v in random_floats(n, 30000.0, 150000.0, seed=seed)],
            "city": lambda n, seed=seed: random_choices(n, cities, seed=seed),
        },
        seed=seed,
    )


def generate_csv(n: int, columns: dict[str, Callable[[int], list[Any]]], seed: int | None = None) -> str:
    dt = generate_table(n, columns, seed=seed)
    return dt.to_csv()


def generate_json(n: int, columns: dict[str, Callable[[int], list[Any]]], seed: int | None = None) -> str:
    dt = generate_table(n, columns, seed=seed)
    return dt.to_json(orient="records")
