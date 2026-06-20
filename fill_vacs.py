import sys

from tqdm import tqdm
from fill_tools.region_coef import GeoFilter
from fill_tools.transport import TransportFilter
from fill_tools.work_format import WorkFormatFilter
from vac_hh.hh_tools2.database import Database
from vac_hh.hh_tools2.models import VacancyView
from credentials import db_connect_string


def merge_results(*lists: list) -> list:
    """
    Объединяет несколько списков словарей по ключу 'id'.
    """
    merged = {}
    for lst in lists:
        if not lst:
            continue
        for item in lst:
            vac_id = item.get("id")
            if vac_id is None:
                continue

            if vac_id not in merged:
                merged[vac_id] = {"id": vac_id}

            merged[vac_id].update(item)

    return list(merged.values())


def empty_vac_fiter(vacancies: list[VacancyView]) -> list:
    """
    Фильтрует вакансии, у которых нет данных в vacancy_data.
    """
    filter_vac = []
    for vac in tqdm(vacancies, desc="Фильтрация", leave=False):
        # Проверка на наличие данных, чтобы избежать KeyError
        if not getattr(vac, "vacancy", None) or not getattr(
            vac.vacancy, "vacancy_data", None
        ):
            filter_vac.append(vac)
    return filter_vac


if __name__ == "__main__":
    Wf_Filter = WorkFormatFilter()
    Geo_Filter = GeoFilter(geo_directory="geos")
    Transport_Filter = TransportFilter(p_count=5)

    db = Database(db_connect_string)
    batch_count = 100

    all_count = db.get_vacancies_count(flyin=True)
    if all_count == 0:
        print("Вакансий не найдено.")
        sys.exit(0)

    print(f"Обработка {all_count} вакансий...")

    for i in range(1, (all_count // batch_count) + 2):
        print(f"\nОбработка страницы {i}...")

        # 1. Получение данных
        vacancies = db.get_vacancies_paginated(per_page=batch_count, page=i, flyin=True)

        if not vacancies:
            continue

        vacancies = empty_vac_fiter(vacancies)

        if not vacancies:
            continue

        try:
            result_transport = Transport_Filter(vacancies)
        except Exception as e:
            print(f"Ошибка при запуске TransportFilter на странице {i}: {e}")
            continue

        result_wf = Wf_Filter(vacancies)
        result_coef = Geo_Filter(vacancies)

        try:
            combined_result = merge_results(result_wf, result_transport, result_coef)
        except Exception as e:
            print(f"Ошибка объединения данных: {e}")
            continue

        for row in tqdm(
            combined_result, desc="Сохранение в БД", unit="vac", leave=False
        ):
            try:
                db.process_vacancy(row)
            except Exception as e:
                print(f"Ошибка записи вакансии {row.get('id')}: {e}")
                continue
