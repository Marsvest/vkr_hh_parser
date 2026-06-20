from datetime import datetime, timedelta
from time import sleep
from threading import Timer

from vac_hh.hh_tools2.alert import AlertBot
from vac_hh.hh_tools2.database import Database

from credentials import db_connect_string, email_sender, email_sender_pwd


class Status:
    def __init__(
        self, timedelta: timedelta, for_who: str | list[str] = "Personal_info_deleted"
    ) -> None:
        """Объявление класса Status

        Args:
            timedelta (timedelta): Раз в какое время отправлять. Например timedelta(hours=24)
            for_who (list[str]): Кому отправлять
        """

        self.timedelta = timedelta
        self.for_who = for_who

    def check(self) -> None:
        """Отправка статусов раз в какое-то время"""

        try:
            next_run = datetime.now() + self.timedelta
            print(f"Следующий запуск в: {next_run.strftime('%H:%M:%S')}")

            bot = AlertBot(
                email_sender,
                email_sender_pwd,
                self.for_who,
            )
            db = Database(db_connect_string)

            bot.send_vacancy(db.get_vacancy_stats())
            print(f"Задание выполнено: {datetime.now().strftime('%H:%M:%S')}")

        except Exception as e:
            print(f"Ошибка: {str(e)}")
            sleep(10)
        finally:
            timer = Timer(self.timedelta.total_seconds(), self.check)
            timer.start()

    def repeat(self):
        """Гениальная рекурсия создающая отдельный поток"""

        timer = Timer(self.timedelta.total_seconds(), self.check)
        timer.start()
