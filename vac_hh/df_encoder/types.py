from dataclasses import dataclass
from typing import Callable, Literal, Union
from sklearn.base import TransformerMixin
from sklearn.preprocessing import MultiLabelBinarizer, LabelEncoder


Method = Literal["fit", "transform"]
SupportedEncoders = Union[MultiLabelBinarizer, LabelEncoder]
Encoder = Union[SupportedEncoders, TransformerMixin, Callable, None]


@dataclass
class Feature:
    encoder: Encoder


@dataclass
class CategoryFeature(Feature):
    pass


Mapping = dict[str, Feature]
