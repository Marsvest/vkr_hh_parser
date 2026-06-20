import multiprocessing as mp
from multiprocessing import Queue
from typing import Any, Dict, List

from tqdm import tqdm


from vac_hh.hh_tools2.models import VacancyView
from vac_hh.hh_tools2.ts_process_re import Finder


class TransportFilter:
    def __init__(self, p_count: int = 5) -> None:
        """
        Инициализация фильтра.
        Args:
            p_count (int): Количество потоков обработки.
        """
        if p_count <= 0:
            raise ValueError("p_count должен быть больше 0")
        self.p_count = p_count

    def __call__(self, vacancies: List[VacancyView]) -> List[Dict[str, Any]]:
        """
        Параллельная обработка списка вакансий.
        """
        if not vacancies:
            return []

        # Явно задаем контекст 'spawn' для Windows и стабильности
        ctx = mp.get_context("spawn")
        queue = ctx.Queue()

        # Разбиваем список на части без использования numpy,
        # так как vacancies - это list[VacancyView], а не numpy array.
        # Это работает быстрее и безопаснее для списков.
        part_vacancies = [vacancies[i :: self.p_count] for i in range(self.p_count)]

        processes = []

        for i, batch in enumerate(part_vacancies):
            # Передаем только данные (batch) и i.
            # Finder создается ВНУТРИ процесса, чтобы избежать проблемы pickling.
            p = ctx.Process(
                target=self._worker_process,
                args=(
                    batch,
                    i,
                    queue,
                ),
            )
            processes.append(p)
            p.start()

        # Ждем завершения всех процессов
        for p in processes:
            p.join()

        # Собираем результаты
        result_parse = []
        # Количество элементов в очереди должно совпадать с кол-вом процессов
        for _ in range(len(processes)):
            if not queue.empty():
                result_parse.extend(queue.get())
            else:
                # Если очередь пуста, значит процесс упал или ничего не отправил
                result_parse.append([])

        # Очищаем память от ссылок на процессы
        self.processes = []
        return result_parse

    @staticmethod
    def _worker_process(
        vacancies_batch: List[VacancyView],
        process_index: int,
        output_queue: Queue,
    ) -> None:
        """
        Статическая функция, выполняемая в отдельном процессе.
        Создаем экземпляр Finder здесь, чтобы он не требовал сериализации.
        """
        try:
            # Инициализация Finder внутри воркера
            finder = Finder()
            local_results = []

            # tqdm внутри процессов в Windows может конфликтовать.
            # Если нужно видеть прогресс, лучше выводить его в главном процессе.
            # Здесь используем простой цикл для стабильности.
            for vacancy in tqdm(
                vacancies_batch, desc=f"Обработка транспорта {process_index}"
            ):
                try:
                    # Формируем текст для поиска
                    query_text = f"{vacancy.description} {vacancy.name}"
                    answer = finder.parse_vacancy(query_text)

                    # Безопасное извлечение данных и преобразование в список
                    # Вместо str(set(...)) используем list для сохранения структуры
                    models = answer.get("model", [])
                    marks = answer.get("mark", [])
                    names = answer.get("name", [])
                    fullnames = answer.get("fullname", [])

                    local_results.append(
                        {
                            "id": vacancy.vacancy_id,
                            "transport_model": list(models) if models else [],
                            "transport_mark": list(marks) if marks else [],
                            "transport_name": list(names) if names else [],
                            "extracted_transport": list(fullnames) if fullnames else [],
                        }
                    )
                except Exception as e:
                    # Логируем ошибку конкретной вакансии, чтобы не сбрасывать весь батч
                    # В продакшене используйте logging.error()
                    print(
                        f"[Worker {process_index}] Error processing {vacancy.vacancy_id}: {e}"
                    )
                    continue

            # Отправляем результат в очередь
            output_queue.put(local_results)

        except Exception as e:
            # Фатальная ошибка в воркере
            print(f"[Worker {process_index}] Fatal error: {e}")
            output_queue.put([])
