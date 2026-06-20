from tqdm import tqdm
from typing import Optional
from sqlalchemy import create_engine, func
from sqlalchemy.orm import Session, selectinload, Query
from sqlalchemy.exc import IntegrityError
from psycopg2 import errors

from vac_hh.hh_tools2.my_types import VacancyStatus
from vac_hh.hh_tools2.models import (
    Base,
    VacancyTable,
    VacancyDataTable,
    ScanInfoTable,
    VacancyView,
)
from api_hh.my_types_lib import Vacancy, TimeSection


class Database:
    def __init__(self, connect_string: str) -> None:
        """Объявление класса Database

        Args:
            connect_string (str): Соединение с бд
        """

        self.engine = create_engine(connect_string)
        Base.metadata.create_all(self.engine)

    def add_timesheet(self, time_section: TimeSection) -> None:
        """Добавляет временной промежуток в бд

        Args:
            time_section (TimeSection): Временной промежуток
        """

        scan_info = ScanInfoTable(
            scan_time_start=time_section.start_date.date,
            scan_time_end=time_section.end_date.date,
        )
        session = Session(self.engine)
        session.add(scan_info)
        session.commit()

    def get_last_timesheet(self) -> Optional[TimeSection]:
        """Возвращает последний записанный временной промежуток

        Returns:
            Optional[TimeSection]: Временной промежуток (если существует)
        """

        session = Session(self.engine)
        scan_info = (
            session.query(ScanInfoTable).order_by(ScanInfoTable.id.desc()).first()
        )

        if scan_info:
            time_section = TimeSection(
                scan_info.scan_time_start,
                scan_info.scan_time_end,
            )
            return time_section

        else:
            return None

    # TODO: TEST
    def get_vacancies(
        self,
        per_page: Optional[int] = None,
        page: Optional[int] = None,
        only_flyin: bool = False,
        crosstables: bool = True,
        verbose: bool = False,
    ) -> list[VacancyView]:
        """Общий метод для получения вакансий
        Args:
            per_page (Optional[int], optional): Пагинация, количество на странице. Defaults to None.
            page (Optional[int], optional): Пагинация, номер страницы. Defaults to None.
            only_flyin (bool, optional): Только вахтовые вакансии. Defaults to False.
            crosstables (bool, optional): Подключать кросс-таблицы. Defaults to True.
            verbose (bool, optional): Вывод прогресс бара. Defaults to False.
        Returns:
            list[VacancyView]: Вакансии
        """
        session = Session(self.engine)
        query: Query = session.query(VacancyView).yield_per(2048)
        pbar: tqdm = tqdm(
            total=per_page or self.get_vacancies_count(flyin=only_flyin),
            desc="Загрузка вакансий",
            unit="вак.",
            disable=not verbose,
        )
        if only_flyin:
            query = query.filter(VacancyView.schedule_name == "Вахтовый метод")
        if per_page and page:
            query = query.offset((page - 1) * per_page).limit(per_page)
        if crosstables:
            query = query.options(
                selectinload(VacancyView.vacancy).selectinload(
                    VacancyTable.vacancy_data
                )
            )
        vacancies: list[VacancyView] = []
        try:
            for vacancy in query:
                vacancies.append(vacancy)
                pbar.update(1)
        finally:
            pbar.close()
            session.close()
        return vacancies

    def get_all_vacancies(self) -> list[VacancyTable]:
        """Возвращает все вакансии

        Returns:
            list[VacancyTable]: Вакансии
        """

        return self.get_vacancies()

    def get_flyin_vacancies(self) -> list[VacancyTable]:
        """Получение вакансий с schedule_name == "Вахтовый метод"

        Returns:
            list[VacancyTable]: Список вакансий
        """

        return self.get_vacancies(only_flyin=True)

    def get_vacancies_paginated(
        self, per_page: int, page: int, flyin: bool = False
    ) -> list[VacancyView]:
        """Получение вакансий по страницам

        Args:
            per_page (int): За страницу
            page (int): Страница
            flyin (bool, optional): Флаг Вахтового метода. Defaults to False

        Raises:
            ValueError: Неверно задан параметр per_page или page

        Returns:
            list[VacancyTable]: Список вакансий страницы
        """

        return self.get_vacancies(per_page=per_page, page=page, only_flyin=flyin)

    def get_vacancies_count(self, flyin: bool = False) -> int:
        """Получение количества вакансий

        Args:
            flyin (bool, optional): Флаг Вахтового метода. Defaults to False

        Returns:
            int: Количество вакансий
        """

        with Session(self.engine) as session:
            if flyin:
                count: int = (
                    session.query(func.count(VacancyView.vacancy_id))
                    .filter(VacancyView.schedule_name == "Вахтовый метод")  # TODO: TEST
                    .scalar()
                )
            else:
                count: int = session.query(func.count(VacancyView.vacancy_id)).scalar()

        return count

    # TODO
    def process_vacancy(self, attrs: dict) -> None:
        """Сохранение вакансии

        Args:
            attrs (dict): Список атрибутов
        """

        with Session(self.engine) as session:
            vacancy_data = VacancyDataTable(
                vacancy_id=attrs["id"],
                extracted_work_format=attrs["work_format"],
                flyout_days_work=attrs["flyout_days_work"],
                extracted_transport=attrs["extracted_transport"],
                transport_mark=attrs["transport_mark"],
                transport_model=attrs["transport_model"],
                transport_name=attrs["transport_name"],
            )
            session.merge(vacancy_data)
            session.commit()

    def add_vacancy(self, vacancy: Vacancy) -> None:
        """Добавляет вакансию в базу данных

        Args:
            vacancy (Vacancy): Вакансия
        """

        # Транзакция
        session = Session(self.engine)
        try:
            with session.begin():
                new_vacancy = VacancyTable(
                    id=vacancy.id,
                    data=vacancy.raw,
                )
                new_vacancy_data = VacancyDataTable(
                    vacancy_id=vacancy.id,
                    coords=str(vacancy.work_coords),
                    extracted_work_format=vacancy.processed_fields.extracted_work_format,
                    extracted_transport=vacancy.processed_fields.extracted_transport,
                    flyout_days_work=vacancy.processed_fields.flyout_days_work,
                    transport_model=vacancy.processed_fields.transport_model,
                    transport_mark=vacancy.processed_fields.transport_mark,
                    transport_name=vacancy.processed_fields.transport_name,
                    salary_coef=vacancy.processed_fields.salary_coef,
                )

                session.merge(new_vacancy)
                session.merge(new_vacancy_data)
        except IntegrityError as e:
            session.rollback()
            if not isinstance(e.orig, errors.UniqueViolation):
                raise e
        except Exception as e:
            session.rollback()
            raise e

    def get_vacancies_in_ts(self, time_section: TimeSection) -> list[int]:
        """Получение вакансий в определенном временном промежутке

        Args:
            time_section (TimeSection): Временной промежуток

        Returns:
            list[int]: Список айди вакансий
        """

        with Session(self.engine) as session:
            vacancies: list[VacancyView] = (
                session.query(VacancyView)
                .filter(
                    VacancyView.published_at >= time_section.start_date.date,
                    VacancyView.published_at <= time_section.end_date.date,
                )
                .all()
            )
            ids: list[int] = [vacancy.vacancy_id for vacancy in vacancies]

        return ids

    # TODO
    def get_vacancy_stats(self) -> VacancyStatus:
        """Статусы базы данных Вакансий

        Returns:
            VacancyStatus: Статусы базы данных Вакансий
        """

        with Session(self.engine) as session:
            stats = session.query(
                func.count(VacancyTable.id).label("Всего"),
                session.query(func.count(VacancyTable.id))
                .filter(VacancyTable.extracted_work_format.isnot(None))
                .scalar_subquery()
                .label("Обработано"),
                session.query(func.count(VacancyTable.id))
                .filter(VacancyTable.extracted_work_format.is_(None))
                .scalar_subquery()
                .label("Необработано"),
                session.query(func.count(VacancyTable.id))
                .filter(
                    VacancyTable.schedule_name == "Вахтовый метод",
                    VacancyTable.extracted_work_format.isnot(None),
                )
                .scalar_subquery()
                .label("Обработано_Вахтовых"),
                session.query(func.count(VacancyTable.id))
                .filter(
                    VacancyTable.schedule_name == "Вахтовый метод",
                    VacancyTable.extracted_work_format.is_(None),
                )
                .scalar_subquery()
                .label("Необработано_Вахтовых"),
            ).first()

        total, processed, unprocessed, flyin_processed, flyin_unprocessed = stats
        result = VacancyStatus(
            total=total,
            processed=processed,
            unprocessed=unprocessed,
            flyin_processed=flyin_processed,
            flyin_unprocessed=flyin_unprocessed,
        )

        return result
