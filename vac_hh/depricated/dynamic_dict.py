from requests import Session


class Dynamicdict:
    def __init__(self) -> None:
        # Инициализация:
        self.session = Session()
        self.dictionary: dict[str, any] = self.get_dictionary()

        # Динамические словари:
        self.SearchField = self.get_from_dictionary("vacancy_search_fields")
        self.Experience = self.get_from_dictionary("experience")
        self.Employment = self.get_from_dictionary("employment")
        self.Schedule = self.get_from_dictionary("schedule")
        self.Industry = self._get_industries()

        self.Area = self._get_areas()
        self.Metro = self._get_metro()
        self.ProfessionalRole = self._get_professional_roles()

        self.VacancyLabel = self.get_from_dictionary("vacancy_label")

    def one_layer_extract(self, items: list[dict[str, any]]) -> list[str]:
        return [item["id"] for item in items]

    def parse_all_ids(
        self, url: str, lead_key: str, key: str, subkey: str
    ) -> list[str]:
        data: list[dict[str, any]] = self.session.get(url).json()
        if lead_key:
            data = data[lead_key]

        ids: list[str] = []

        def extract_ids(items: list[dict[str, any]]) -> None:
            for item in items:
                ids.append(item[key])
                if subkey in item:
                    extract_ids(item[subkey])

        extract_ids(data)
        return ids

    def get_dictionary(self) -> dict[str, any]:
        return self.session.get("https://api.hh.ru/dictionaries").json()

    def get_from_dictionary(self, key: str) -> list[str]:
        return self.one_layer_extract(self.dictionary[key])

    def _get_areas(self) -> list[str]:
        return self.parse_all_ids("https://api.hh.ru/areas", "", "id", "areas")

    def _get_professional_roles(self) -> list[str]:
        return self.parse_all_ids(
            "https://api.hh.ru/professional_roles", "categories", "id", "roles"
        )

    def _get_industries(self) -> list[str]:
        return self.parse_all_ids(
            "https://api.hh.ru/industries", "", "id", "industries"
        )

    def _get_metro(self) -> list[str]:
        return self.parse_all_ids("https://api.hh.ru/metro", "", "id", "lines")


dynamic_dict = Dynamicdict()

# Вывод значений атрибутов
print("SearchField:", dynamic_dict.SearchField)
print("Experience:", dynamic_dict.Experience)
print("Employment:", dynamic_dict.Employment)
print("Schedule:", dynamic_dict.Schedule)
print("Industry:", dynamic_dict.Industry)
print("Area:", dynamic_dict.Area)
print("ProfessionalRole:", dynamic_dict.ProfessionalRole)
print("VacancyLabel:", dynamic_dict.VacancyLabel)
print(dynamic_dict.Metro)

# @dataclass
# class VacancySearchParams:
#     page: range = range(0, 100 + 1)
#     per_page: int = 100
#     search_field: list[str] = dynamic_dict.SearchField
#     experience: list[str] = dynamic_dict.Experience
#     employment: list[str] = dynamic_dict.Employment
#     schedule: list[str] = dynamic_dict.Schedule
#     area: list[str] = dynamic_dict.Area
#     metro: list[str] = dynamic_dict.Metro
#     professional_role: list[str] = dynamic_dict.ProfessionalRole
#     industry: list[str] = dynamic_dict.Industry
#     # employer_id = None
#     # currency = None
#     # salary = None ???
#     label: list[str] = dynamic_dict.VacancyLabel
#     only_with_salary: bool = [True, False]
#     period: range = range(0, 365 + 1)
#     date_from: datetime = datetime(2025, 3, 3, 0, 0, 0).isoformat()
