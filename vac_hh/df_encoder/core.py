import pandas as pd
import dill
from numpy import ndarray
from typing import Callable
from pandas import DataFrame
from sklearn.base import TransformerMixin
from sklearn.preprocessing import MultiLabelBinarizer, LabelEncoder

from vac_hh.df_encoder.exceptions import NotSupportedException
from vac_hh.df_encoder.types import Method, Mapping, Encoder
from vac_hh.df_encoder.features import CategoryFeature
from vac_hh.df_encoder.dataframe import EncodedDataFrame
from vac_hh.df_encoder.utils import find_column_places


class DataFrameEncoder:
    """Object for auto-encoding DataFrames"""

    method: Method

    def __init__(self, mapping: Mapping) -> None:
        self.mapping = mapping

    def _apply_encoder(self, encoder: Encoder, data: ndarray) -> ndarray:
        """Applies 2-way encoder using selected method

        Args:
            encoder (Encoder): Encoder
            data (ndarray): Data to encode

        Returns:
            ndarray: Encoder's output
        """
        if self.method == "fit":
            return encoder.fit_transform(data)
        elif self.method == "transform":
            return encoder.transform(data)
        else:
            raise ValueError("self.method not set")

    def _apply(
        self,
        dataframe: DataFrame,
        method: Method,
        save_not_encoded: bool,
    ) -> EncodedDataFrame:
        """Applies all encoders using selected method to DataFrame

        Args:
            dataframe (DataFrame): DataFrame to encode
            method (Method): 'fit' or 'transform'
            save_not_encoded (bool): Save not encoded columns

        Raises:
            NotSupportedError: Not Supported Encoder

        Returns:
            EncodedDataFrame: Encoded DataFrame
        """
        self.method = method
        dataframe = dataframe.reset_index().drop(columns=["index"])

        processed_columns: list[str] = []

        if not save_not_encoded:
            useless_columns = list(
                set(dataframe.columns) - set(column for column in self.mapping.keys())
            )
            dataframe = dataframe.drop(columns=useless_columns)

        for column, feature in self.mapping.items():
            encoder = feature.encoder
            if column in dataframe.columns:
                if isinstance(encoder, TransformerMixin):
                    if isinstance(encoder, MultiLabelBinarizer):
                        transformed = self._apply_encoder(
                            encoder=encoder, data=dataframe[column]
                        )
                        encoded_columns: list[str] = [
                            f"{column}_{cls}" for cls in encoder.classes_
                        ]
                        transformed_df = DataFrame(
                            transformed,
                            columns=encoded_columns,
                        )
                        dataframe = pd.concat([dataframe, transformed_df], axis=1)
                        dataframe.drop(column, axis=1, inplace=True)

                        if isinstance(feature, CategoryFeature):
                            processed_columns.extend(encoded_columns)
                            continue

                    elif isinstance(encoder, LabelEncoder):
                        dataframe[column] = self._apply_encoder(
                            encoder=encoder, data=dataframe[column]
                        )
                    else:
                        try:
                            dataframe[column] = self._apply_encoder(
                                encoder=encoder, data=dataframe[column]
                            )
                        except Exception:
                            raise NotSupportedException(
                                f'Encoder "{encoder}" is not supported.'
                            )
                elif isinstance(encoder, Callable):
                    dataframe[column] = dataframe[column].apply(encoder)

                if isinstance(feature, CategoryFeature):
                    processed_columns.append(column)

        return EncodedDataFrame(
            dataframe=dataframe,
            cat_features=find_column_places(dataframe, column_names=processed_columns),
        )

    def fit(
        self, dataframe: DataFrame, save_not_encoded: bool = False
    ) -> EncodedDataFrame:
        """Returns fitted and encoded DataFrame

        Args:
            dataframe (DataFrame): DataFrame to encode
            save_not_encoded (bool, optional): Save not encoded columns. Defaults to False.

        Returns:
            EncodedDataFrame: Encoded DataFrame
        """
        return self._apply(
            dataframe=dataframe, method="fit", save_not_encoded=save_not_encoded
        )

    def transform(
        self, dataframe: DataFrame, save_not_encoded: bool = False
    ) -> EncodedDataFrame:
        """Returns encoded DataFrame using previous fitting

        Args:
            dataframe (DataFrame): DataFrame to encode
            save_not_encoded (bool, optional): Save not encoded columns. Defaults to False.

        Returns:
            EncodedDataFrame: Encoded DataFrame
        """
        return self._apply(
            dataframe=dataframe,
            method="transform",
            save_not_encoded=save_not_encoded,
        )

    def get_mapping(self) -> Mapping:
        """Returns DataFrame Mapping

        Returns:
            Mapping: Mapping of encoded DataFrame
        """
        return self.mapping

    def get_encoder(self, column_name: str) -> Encoder:
        """Returns the column's encoder

        Args:
            column_name (str): name of column

        Returns:
            Encoder: Encoder bounded to column
        """
        return self.mapping[column_name].encoder

    def save(self, path: str) -> None:
        with open(path, "wb") as file:
            dill.dump(self, file)

    @staticmethod
    def load(path: str) -> "EncodedDataFrame":
        with open(path, "rb") as file:
            loaded = dill.load(file)
            return loaded
