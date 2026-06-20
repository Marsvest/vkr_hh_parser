from datetime import timedelta

from api_hh.my_types_lib import TimeSection


class TimeManager:
    def separate_timesection(
        self, time_section: TimeSection, batch_size: timedelta
    ) -> list[TimeSection]:
        """Разбивает TimeSection на отрезки времени размером batch_size.

        Args:
            time_section (TimeSection): Большой временной отрезок.
            batch_size (timedelta): Время в каждом отрезке.

        Returns:
            list[TimeSection]: Отрезки времени размером batch_size.
        """

        separated_time: list[TimeSection] = []
        current_start = time_section.start_date.date

        while current_start < time_section.end_date.date:
            current_end = min(current_start + batch_size, time_section.end_date.date)
            separated_time.append(TimeSection(current_start, current_end))
            current_start = current_end

        return separated_time

    def split_timesection_to_n(
        self, time_section: TimeSection, batch_count: int = 2
    ) -> list[TimeSection]:
        """Разбивает TimeSection на N равных отрезков.

        Args:
            time_section (TimeSection): Временной отрезок для разбиения.
            batch_count (int): Количество отрезков. По умолчанию 2.

        Returns:
            list[TimeSection]: Список из N отрезков времени.
        """

        total_duration = time_section.end_date.date - time_section.start_date.date
        batch_size = total_duration / batch_count

        separated_time = self.separate_timesection(time_section, batch_size)

        return separated_time
