# SPDX-FileCopyrightText: 2025 Aindo SpA
#
# SPDX-License-Identifier: MIT

"""Verify that techniques never modify their input data."""

from collections.abc import Callable

import pandas as pd
import pytest

from aindo.anonymize.config import ALL_TECHNIQUES
from aindo.anonymize.techniques import (
    Binning,
    CharacterMasking,
    DataNulling,
    Identity,
    KeyHashing,
    Mocking,
    PerturbationCategorical,
    PerturbationNumerical,
    Swapping,
    TopBottomCodingCategorical,
    TopBottomCodingNumerical,
)
from aindo.anonymize.techniques.base import BaseSingleColumnTechnique, BaseTechnique
from tests.anonymize.conftest import SEED

# Pairs of (technique factory, column fixture name).
# Parameters are chosen so that the technique actually alters the data.
CASES: list[tuple[Callable[[], BaseTechnique], str]] = [
    (lambda: Binning(bins=3), "numerical_column"),
    (lambda: CharacterMasking(mask_length=3), "string_column"),
    (lambda: DataNulling(), "integer_column"),
    (lambda: Identity(), "integer_column"),
    (lambda: KeyHashing(key="secret key"), "string_column"),
    (lambda: Mocking(data_generator="name", seed=SEED), "string_column"),
    (lambda: PerturbationCategorical(alpha=1.0, seed=SEED), "categorical_column"),
    (lambda: PerturbationNumerical(alpha=1.0, seed=SEED), "integer_column"),
    (lambda: PerturbationNumerical(alpha=1.0, seed=SEED), "numerical_column"),
    (lambda: Swapping(alpha=1.0, seed=SEED), "integer_column"),
    (lambda: Swapping(alpha=1.0, seed=SEED), "string_column"),
    (lambda: TopBottomCodingCategorical(q=0.1), "categorical_column"),
    (lambda: TopBottomCodingNumerical(q=0.2), "numerical_column"),
]
CASE_IDS: list[str] = [f"{factory().__class__.__name__}-{column}" for factory, column in CASES]


def test_all_techniques_covered():
    covered: set[type[BaseTechnique]] = {factory().__class__ for factory, _ in CASES}
    assert covered == set(ALL_TECHNIQUES)


@pytest.mark.parametrize(("factory", "column_name"), CASES, ids=CASE_IDS)
def test_anonymize_does_not_mutate_input(
    factory: Callable[[], BaseTechnique], column_name: str, request: pytest.FixtureRequest
):
    # Deep copy: never pass the session-scoped fixture itself, to avoid corrupting other tests on failure.
    dataframe: pd.DataFrame = request.getfixturevalue(column_name).copy(deep=True).to_frame(name="col")
    expected: pd.DataFrame = dataframe.copy(deep=True)

    factory().anonymize(dataframe)

    pd.testing.assert_frame_equal(dataframe, expected)


@pytest.mark.parametrize(("factory", "column_name"), CASES, ids=CASE_IDS)
def test_anonymize_column_does_not_mutate_input(
    factory: Callable[[], BaseTechnique], column_name: str, request: pytest.FixtureRequest
):
    technique: BaseTechnique = factory()
    if not isinstance(technique, BaseSingleColumnTechnique):
        pytest.skip("Not a single-column technique")

    col: pd.Series = request.getfixturevalue(column_name).copy(deep=True)
    expected: pd.Series = col.copy(deep=True)

    technique.anonymize_column(col)

    pd.testing.assert_series_equal(col, expected)
