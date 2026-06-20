from catboost import Pool
from numpy import ndarray
from pandas import DataFrame


def encoded_df_to_pool(dataframe: DataFrame, cat_features: list[int]) -> Pool:
    numpy_df: ndarray = dataframe.to_numpy().astype(int)

    if len(cat_features) > 0:
        pool: Pool = Pool(numpy_df, cat_features=cat_features)
    else:
        pool: Pool = Pool(numpy_df)

    return pool
