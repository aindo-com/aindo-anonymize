# SPDX-FileCopyrightText: 2025 Aindo SpA
#
# SPDX-License-Identifier: MIT

"""A high-level interface for orchestrating the anonymization process."""

import itertools
from collections.abc import Hashable

import pandas as pd

from aindo.anonymize.config import BaseSpec, Config


class AnonymizationPipeline:
    """A high-level interface for orchestrating the anonymization process.

    This class provides a quick way to apply anonymization techniques to a dataset,
    allowing users to run anonymization pipelines with minimal setup.

    The resulting dataset will contain only the columns where a technique has been applied.
    To retain a column with its original data, use the Identity technique.

    Attributes:
        config: Configuration that specifies the anonymization steps to execute.
    """

    config: Config

    def __init__(self, config: Config) -> None:
        self.config = config

    def run(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        """Runs the anonymization steps defined in the configuration against the input data.

        Args:
            dataframe: The input data to be anonymized.

        Returns:
            The anonymized version of the input data.
        """
        if len(self.config.steps) == 0:
            return pd.DataFrame()

        used_cols: set[Hashable] = set(
            itertools.chain.from_iterable(step.columns or dataframe.columns for step in self.config.steps)
        )
        columns: dict[Hashable, pd.Series] = {name: dataframe[name] for name in dataframe.columns if name in used_cols}

        for step in self.config.steps:
            method: BaseSpec = step.method
            names: list[Hashable] = list(step.columns) if step.columns is not None else list(columns)
            step_input = pd.DataFrame({name: columns[name] for name in names}, copy=False)
            anonymized: pd.DataFrame = method.anonymize(step_input)
            if step.columns is None:
                columns = {name: anonymized[name] for name in anonymized.columns}
            else:
                columns.update({name: anonymized[name] for name in names})

        return pd.DataFrame(columns, copy=False)
