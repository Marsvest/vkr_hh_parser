from pandas import DataFrame

from vac_hh.df_encoder.integrations.catboost import encoded_df_to_pool, Pool


class EncodedDataFrame(DataFrame):
    """Class for operate Encoded DataFrame object"""

    _metadata = ["cat_features"]

    @property
    def _constructor(self):
        return EncodedDataFrame

    def __init__(self, dataframe: DataFrame, cat_features: list[int] = []) -> None:
        super().__init__(dataframe)
        self.cat_features = cat_features

    def to_catboost(self) -> Pool:
        return encoded_df_to_pool(dataframe=self, cat_features=self.cat_features)
