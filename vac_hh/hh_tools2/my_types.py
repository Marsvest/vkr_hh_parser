from dataclasses import dataclass
from enum import Enum


class AlertLevel(Enum):
    """Тип данных алертов

    Args:
        Enum (_type_): Значения алертов
    """

    message = "message"
    warning = "warning"
    critical = "critical"


@dataclass
class ModelAnswer:
    """Тип данных для ответа модели"""

    class Type(Enum):
        """Тип транспорта

        Args:
            Enum (_type_): Значения транспортов
        """

        transport = "ts"
        work_format = "wf"
        not_set = "none"

    text: str
    prediction: float
    type: Type


@dataclass
class VacancyStatus:
    """Статусы бд"""

    total: int
    processed: int
    unprocessed: int
    flyin_processed: int
    flyin_unprocessed: int
