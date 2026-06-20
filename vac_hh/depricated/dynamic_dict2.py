from time import sleep
from requests import Session
from tqdm import tqdm


class DynamicDict:
    session = Session()
    data = [
        "Нефтегазконсалт",
        "KazDrobStone",
        "ИП ООО SHALE RESOURCES",
        "ВостокУгольПром",
        "Vangard (Вангард)",
        "СИАТЕХ",
        "Веслополова Анна",
        "Бакшеева Анна",
    ]

    def get_all_employer_ids(self, name: str) -> list[int]:
        base_url = "https://api.hh.ru/employers"
        params = {
            "text": name,
            "per_page": 100,
        }  # максимальное количество элементов на странице
        all_employer_ids = []

        page = 0
        while True:
            params["page"] = page
            response = self.session.get(base_url, params=params)
            data = response.json()

            if not data["items"]:
                break  # если на странице нет элементов, прерываем цикл

            # Перебираем все элементы на текущей странице
            for item in data["items"]:
                all_employer_ids.append(int(item["id"]))

            page += 1

        return all_employer_ids

    def get_employers_ids(self) -> list[int]:
        items = []

        for company in tqdm(self.data):
            item = self.get_all_employer_ids(company)
            items.extend(item)
            sleep(1.5)

        with open("companies_ids.txt", "w") as f:
            f.write(str(items))

        # with open("companies_ids.txt", "r") as f:
        #     items = eval(f.read())

        return items
