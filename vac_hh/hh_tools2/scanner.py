from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional
from tqdm import tqdm
from time import sleep
from hltext_model import FastModel

from vac_hh.hh_tools2.database import Database
from vac_hh.hh_tools2.my_types import AlertLevel
from vac_hh.hh_tools2.time_manager import TimeManager
from vac_hh.hh_tools2.alert import AlertBot
from vac_hh.hh_tools2.vacancy_process import process_single_vacancy, get_all_files
from vac_hh.hh_tools2.ts_process_re import Finder
from api_hh.api_hh import ApiHh
from api_hh.my_types_lib import Vacancy, TimeSection
from api_hh.utils import get_nowtime_msk

from credentials import email_sender, email_sender_pwd, db_connect_string


class Mode:
    """Режим сканирования"""

    class n_split:
        """Режим: деление промежутка на N равных частей"""

        pass

    @dataclass
    class timedelta_split:
        """Режим: деление промежутка на заданные (timedelta) части"""

        td: timedelta


class Scanner:
    geo_path = "vac_hh/add_info/geos"

    def __init__(self, mode: Mode = Mode.n_split) -> None:
        """Объявление класса Scanner

        Args:
            mode (Mode, optional): Выбор режима. Defaults to Mode.n_split.
        """

        self.api = ApiHh()
        self.time = TimeManager()
        self.database = Database(db_connect_string)
        self.bot = AlertBot(sender=email_sender, sender_pwd=email_sender_pwd)
        self.mode = mode
        self.finder = Finder()

        self.model = FastModel()

    def parse_vacancies(self, vacancies_ids: list[str]) -> None:
        """Получает подробную информацию о вакансии и сохраняет в бд

        Args:
            vacancies_ids (list[str]): Список айди вакансий
        """

        for vacancy_id in tqdm(vacancies_ids):
            vacancy: Optional[Vacancy] = self.api.vacancy.get(vacancy_id=vacancy_id)
            if not vacancy:
                continue

            result_vacancy = process_single_vacancy(
                vacancy, self.finder, get_all_files(self.geo_path), self.model
            )

            self.database.add_vacancy(result_vacancy)
            sleep(2.5)

    def make_scan(self, time_section: TimeSection) -> None:
        """Производит сканирование во временном промежутке

        Args:
            time_section (TimeSection): Временной промежуток
        """

        def recursive(time_section: TimeSection) -> list[int]:
            """Функция для рекурсии. Производит поиск вакансий

            Args:
                time_section (TimeSection): Временной промежуток

            Returns:
                list[int]: Айди вакансий
            """

            count: int = self.api.vacancy.count(time_section=time_section)
            if count > 2000:
                vacancies_ids: list[int] = []
                sep_time_sections: list[TimeSection] = self.time.split_timesection_to_n(
                    time_section, count // 2000 + 1
                )

                for sep_time_sec in sep_time_sections:
                    vacancies_ids.extend(recursive(sep_time_sec))

                return vacancies_ids
            else:
                vacancies_ids: list[int] = self.api.vacancy.search(
                    time_section=time_section, count=count
                )
                return vacancies_ids

        def process_iteration(iter_time_section: TimeSection) -> None:
            """Сохраняет вакансии за промежуток

            Args:
                iter_time_section (TimeSection): Временной промежуток
            """

            vacancies_ids: list[int] = recursive(iter_time_section)
            if len(vacancies_ids) > 0:
                saved_ids: list[int] = self.database.get_vacancies_in_ts(iter_time_section)
                cleaned_ids: list[int] = list(set(vacancies_ids) - set(saved_ids))

                self.parse_vacancies(cleaned_ids)

        def process_mode_ts() -> list[TimeSection]:
            """Преобразованиевременного промежутка

            Returns:
                list[TimeSection]: Список временных промежутков
            """

            if isinstance(self.mode, Mode.n_split):
                time_sections: list[TimeSection] = self.time.split_timesection_to_n(
                    time_section, all_count // 2000 + 1
                )
                return time_sections

            elif isinstance(self.mode, Mode.timedelta_split):
                time_sections: list[TimeSection] = self.time.separate_timesection(
                    time_section, self.mode.td
                )
                return time_sections

        all_count: int = self.api.vacancy.count(time_section=time_section)
        working_time_msg: str = (
            str(all_count) + " - " + str(round(all_count * 1.75 / 60**2, 1)) + "ч."
        )

        print(time_section)
        print(working_time_msg)
        time_sections: list[TimeSection] = process_mode_ts()

        for iter_time_section in tqdm(time_sections):
            try:
                process_iteration(iter_time_section)
            except Exception as e:
                # Общая обработка исключения
                print(e)
                print("TimeSection остановки: ", iter_time_section)
                self.database.add_timesheet(
                    TimeSection(
                        time_section.start_date.date, iter_time_section.start_date.date
                    )
                )
                self.bot.send_message(e, iter_time_section, level=AlertLevel.critical)
                raise e

        self.database.add_timesheet(time_section)

    def make_scan_to_now(self) -> None:
        """Производит сканирование с точки остановки предыдущего сканирования (из бд) до настоящего времени"""

        last_timesheet: Optional[TimeSection] = self.database.get_last_timesheet()

        if last_timesheet:
            last_time: datetime = last_timesheet.end_date.date
            time_section = TimeSection(last_time, get_nowtime_msk())

            self.make_scan(time_section)
        else:
            print("Предыдущих сканирований не обнаружено!")
