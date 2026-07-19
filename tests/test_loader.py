"""Tests for data loader module."""

from __future__ import annotations

import pandas as pd

from app.services.loader import PostgresLoader


class TestPostgresLoader:
    def test_load_empty_dataframe(self):
        loader = PostgresLoader()
        result = loader.load(pd.DataFrame())
        assert result == 0

    def test_chunk_size_default(self):
        loader = PostgresLoader()
        assert loader.chunk_size == 10000

    def test_chunk_size_custom(self):
        loader = PostgresLoader(chunk_size=500)
        assert loader.chunk_size == 500
