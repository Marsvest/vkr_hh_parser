from pandas import DataFrame


def find_column_places(dataframe: DataFrame, column_names: list[str]) -> list[int]:
    return [dataframe.columns.get_loc(col) for col in column_names]
