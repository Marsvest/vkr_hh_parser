import os
from pathlib import Path
import geopandas as gpd
from tqdm import tqdm
from shapely.geometry import Point
from geopandas import GeoDataFrame

from vac_hh.add_info.geos.geo_table import table
from vac_hh.hh_tools2.models import VacancyView


class GeoFilter:
    def __init__(self, geo_directory: str) -> None:
        self.file_paths: list[str] = self.get_all_files(geo_directory)

    def __call__(self, vacs: list[VacancyView]) -> list:
        """Поиск регионального коэфициента

        Args:
            vacs (list): Список вакансий
            file_paths (list): Массив путей к файлам geojson с инеформацией о региональном коэф.

        Returns:
            list: Массив вакансий с информацией о коэфициенте.
        """
        result_coef = []
        for vac in tqdm(vacs, desc="Обработка коэффициента"):
            if vac.coords and " " in vac.coords:
                lat, lng = vac.coords.split(" ")
            else:
                continue
            point = Point(lng, lat)
            coef = self.find_coef(point)
            if coef:
                result_coef.append({"id": vac.vacancy_id, "salary_coef": coef})
        return result_coef

    def get_all_files(self, geo_directory: str) -> list[str]:
        """Возвращает массив файлов geojson'ов

        Args:
            geo_directory (str): Получает на вход директорию к папкам с geojson'нами

        Returns:
            list: Массив путей к каждому geojson'у в директории
        """
        geo_path = Path(geo_directory)
        return [str(p) for p in geo_path.rglob("*.geojson") if p.is_file()]

    def find_point(point: Point, map: GeoDataFrame) -> str:
        """Вычисляет название района по входной точке

        Args:
            point (Point): Геометрическая точка
            map (GeoDataFrame): Границы районов и и название

        Returns:
            _type_: Возвращает название региона
        """
        if map.geometry.contains(point).any():
            areas = map[map.geometry.contains(point)]
            area = areas["district"].tolist()[0]

            return area

    def find_coef(self, point: Point) -> float:
        """Находит региональный коэффициент

        Args:
            point (Point): Геометрическая точка
            file_paths (list): Файлы geojson для всех регионов

        Returns:
            float: Коэф. из таблицы, соответсвующий району. Или None, если регионне найден
        """
        for file_path in self.file_paths:
            map_df: GeoDataFrame = gpd.read_file(file_path)
            area = self.find_point(point, map_df)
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
                    print(area)
                    print(entity)
                    return None
