import re
from datetime import timedelta
from tqdm import tqdm
from hltext_model import FastModel

from vac_hh.hh_tools2.models import VacancyView


class WorkFormatFilter:
    model: FastModel
    hash_map: dict

    def __init__(self) -> None:
        self.model: FastModel = FastModel()
        self.hash_map: dict = {}

    def __call__(self, vacancies: list[VacancyView]) -> list:
        result_wf = self.wf_process(vacancies)
        for row in result_wf:
            text = row["work_format"]
            intervals = str(self.interval_filter(text))
            row["flyout_days_work"] = intervals

        return result_wf

    def interval_filter(self, text: str) -> list[tuple[timedelta, timedelta]]:
        """Вычленяет из текста временные интервалы (график работы)
        Args:
            text (str): Текст из work_format

        Returns:
            list[tuple[timedelta, timedelta]]: Массив из временных интервалов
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
                        td = (
                            timedelta(weeks=float(start)),
                            timedelta(weeks=float(end)),
                        )
                    elif mode.startswith("мес"):
                        td = (
                            timedelta(days=float(start) * 30),
                            timedelta(days=float(end) * 30),
                        )
                    else:
                        td = (timedelta(days=float(start)), timedelta(days=float(end)))

                    if not (
                        (
                            timedelta(days=10).days
                            <= td[0].days
                            <= timedelta(days=180).days
                        )
                        and (
                            timedelta(days=10).days
                            <= td[1].days
                            <= timedelta(days=180).days
                        )
                    ):
                        continue

                    all_answers.append(td)

        return all_answers

    def wf_process(self, vacancies: list[VacancyView]) -> list:
        """Возвращает массив вакансий с описанием

        Args:
            vacancies (list): Массив вакансий
            hash_map (dict): Словарь в который добавляется описание (work_format)

        Returns:
            list: Массив вакансий с описанием
        """
        result_wf = []

        for vacancy in tqdm(vacancies, desc="Обработка формата работы"):
            work_format = self.hash_map.get(vacancy.description)
            if work_format:
                result_wf.append(
                    {
                        "id": vacancy.vacancy_id,
                        "description": vacancy.description,
                        "work_format": work_format,
                    }
                )
            else:
                work_format = self.model.predict_transport(vacancy.description)
                self.hash_map[vacancy.description] = work_format
                result_wf.append(
                    {
                        "id": vacancy.vacancy_id,
                        "description": vacancy.description,
                        "work_format": work_format,
                    }
                )
        return result_wf
