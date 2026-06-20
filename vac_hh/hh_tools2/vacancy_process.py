import os
import re
from datetime import timedelta
from shapely.geometry import Point
import geopandas as gpd
from geopandas import GeoDataFrame
from pathlib import Path
from hltext_model import FastModel

from vac_hh.hh_tools2.ts_process_re import Finder
from vac_hh.add_info.geos.geo_table import table
from api_hh.my_types_lib import Vacancy


def check_answer(answer: dict, check: str) -> str | None:
    """Проверка на пустоту

    Args:
        answer (dict)
        check (str)

    Returns:
        str | None
    """

    if len(answer[f"{check}"]):
        return str(set(answer[f"{check}"]))
    else:
        return None


def process_single_vacancy(
    vacancy: Vacancy,
    finder: Finder,
    geo_Files: list[str],
    model: FastModel,
) -> Vacancy:
    """Обработка одной вакансии

    Args:
        vacancy (Vacancy): Вакансия
        finder (Finder): Finder
        geo_Files (list[str]): Гео данные
        model (FastModel): Модель FastModel
    """

    work_format = model.predict_transport(vacancy.description)
    vacancy.processed_fields.extracted_work_format = work_format

    vacancy.processed_fields.flyout_days_work = str(filter2(work_format))

    if vacancy.work_coords:
        point = Point(vacancy.work_coords.lng, vacancy.work_coords.lat)
        coef = find_coef(point, geo_Files)
        if coef:
            vacancy.processed_fields.salary_coef = coef

    answer = finder.parse_vacancy(vacancy.description + " " + vacancy.name)
    vacancy.processed_fields.transport_model = check_answer(answer, "model")
    vacancy.processed_fields.transport_mark = check_answer(answer, "mark")
    vacancy.processed_fields.transport_name = check_answer(answer, "name")
    vacancy.processed_fields.extracted_transport = check_answer(answer, "fullname")

    return vacancy


def get_all_files(geo_directory: str) -> list[str]:
    """Получение всех гео данных

    Args:
        geo_directory (str): Путь до файлов гео

    Returns:
        list[str]: Все данные
    """

    geo_path = Path(geo_directory)
    return [str(p) for p in geo_path.rglob("*.geojson") if p.is_file()]


def filter2(text: str) -> list[tuple[timedelta, timedelta]]:
    """Возвращает всевозможные вариации вахты в timedelta

    Args:
        text (str): Формат работы

    Returns:
        list[tuple[timedelta, timedelta]]: все
    """

    pattern = r"(\d{1,2})\s*(?:(недел.*|мес.*?|дн.*?)|)\s*(?:[\/|\\xх*-+]|\s(?:на|через|работы?|отдыха?|,|)\s)*(\d{1,2})"
    all_answers = []
    if text:
        answers: list[tuple[str, str, str]] = re.findall(pattern, text.lower())
        for answ in answers:
            if len(answ) == 3:
                start, mode, end = answ
                td = (timedelta(days=0), timedelta(days=0))

                if mode.startswith("недел"):
                    td = (timedelta(weeks=float(start)), timedelta(weeks=float(end)))
                elif mode.startswith("мес"):
                    td = (
                        timedelta(days=float(start) * 30),
                        timedelta(days=float(end) * 30),
                    )
                else:
                    td = (timedelta(days=float(start)), timedelta(days=float(end)))

                if not (
                    (timedelta(days=10).days <= td[0].days <= timedelta(days=180).days)
                    and (
                        timedelta(days=10).days
                        <= td[1].days
                        <= timedelta(days=180).days
                    )
                ):
                    continue

                all_answers.append(td)

    return all_answers


def find_point(point: Point, map: GeoDataFrame) -> str:
    """Возвращает географическую область, в которой находится точка на карте

    Args:
        point (Point): Точка
        map (GeoDataFrame): Карта

    Returns:
        str: Область
    """

    if map.geometry.contains(point).any():
        areas = map[map.geometry.contains(point)]
        area = areas["district"].tolist()[0]

        return area


def find_coef(point: Point, file_paths: list[str]) -> float:
    """Находит коэффицент соотвествующий региону

    Args:
        point (Point): Точка
        file_paths (list[str]): Пути к гео файлам

    Returns:
        float: Районный коэффицент прибавки к ЗП
    """

    for file_path in file_paths:
        map_df: GeoDataFrame = gpd.read_file(file_path)
        area = find_point(point, map_df)
        if area:
            # Поиск района
            for k, v in table.items():
                if area.lower() in k.lower():
                    return v

            # Поиск субъекта (область/край)
            try:
                entity = os.path.basename(file_path).split("_")[0]
                return table[entity]
            except KeyError:
                return None
