import re
from pandas import DataFrame
from pymorphy3 import MorphAnalyzer
from string import punctuation, whitespace

symbols = punctuation + whitespace


def read_csv(filepath: str, key: str) -> tuple[str, str]:
    """Чтение файла csv

    Args:
        filepath (str): Путь
        key (str): Разделение по ключу

    Returns:
        tuple[str,str]: Два списка
    """

    text1, text2 = [], []

    with open(filepath, encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        data = line.strip("\n").split(key)
        if len(data) > 2:
            print(data)
        else:
            text1.append(data[0])
            text2.append(data[1])

    return text1, text2


class Finder:
    morph = MorphAnalyzer()
    pattern = r"\s{0}[^a-zа-я]"

    def __init__(self):
        """Объявление класса Finder"""

        text1, text2 = read_csv("vac_hh/add_info/ts_files/models_names2.csv", "|||")
        df = DataFrame(data={"mark": text1, "model": text2})

        with open("vac_hh/add_info/ts_files/transport_types.txt", encoding="utf-8") as f:
            data = [line.strip() for line in f.readlines()]
        data2 = []
        for full_word in data:
            word_forms = []
            for word in full_word.split():
                new_word = self.morph.parse(word)[0]
                word_forms.append([i.word for i in new_word.lexeme])

            min_len = min(len(form) for form in word_forms)
            for i in range(0, min_len):
                data2.append(" ".join(form[i] for form in word_forms))

        self.data = data2
        self.models = [
            i.model
            for _, i in df.iterrows()
            if not i.model.isnumeric() and len(i.model) > 5
        ]
        self.marks = [i.mark for _, i in df.iterrows() if len(i.mark) > 5]
        self.full = [f"{i.mark} {i.model}" for _, i in df.iterrows()]

    def find_in_str(self, string: str, keyword: str) -> list[str]:
        """Поиск по строке

        Args:
            string (str): Строка
            keyword (str): Ключ

        Returns:
            list[str]: Соответсвия
        """

        matches = re.findall(
            self.pattern.format(re.escape(keyword.lower())), string.lower()
        )
        return matches

    def parse_vacancy(self, description: str) -> dict:
        """Парсим вакансию

        Args:
            description (str): Описание

        Returns:
            dict: _description_
        """

        answer = {"model": [], "mark": [], "name": [], "fullname": []}

        # Проверка модели
        for model_name in self.models:
            matches = self.find_in_str(description, model_name)
            if matches:
                matches = set(
                    self.morph.parse(match.strip(symbols))[0].normal_form
                    for match in matches
                )
                answer["model"] = [i for i in matches]

        # Проверка марки
        for mark_name in self.marks:
            matches = self.find_in_str(description, mark_name)
            if matches:
                matches = set(
                    self.morph.parse(match.strip(symbols))[0].normal_form
                    for match in matches
                )
                answer["mark"] = [i for i in matches]

        # Проверка типа
        for type_name in self.data:
            matches = self.find_in_str(description, type_name)
            if matches:
                matches = set(
                    self.morph.parse(match.strip(symbols))[0].normal_form
                    for match in matches
                )
                answer["name"] = [i for i in matches]

        # Проверка полного названия ТС
        for full_name in self.full:
            matches = self.find_in_str(description, full_name)
            if matches:
                matches = set(
                    self.morph.parse(match.strip(symbols))[0].normal_form
                    for match in matches
                )
                answer["fullname"] = [i for i in matches]

        return answer
