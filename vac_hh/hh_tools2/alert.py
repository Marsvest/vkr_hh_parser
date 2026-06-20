from typing import Any, Optional
from email_send import Email
from jinja2 import Environment, FileSystemLoader
from datetime import datetime

from vac_hh.hh_tools2.my_types import AlertLevel, VacancyStatus
from api_hh.my_types_lib import TimeSection


class AlertBot:
    def __init__(
        self,
        sender: str,
        sender_pwd: str,
        for_who: str | list[str] = "Personal_info_deleted",
    ) -> None:
        """Объявление класса AlertBot (ТЫ БОТ)

        Args:
            sender (str): Отправитель.
            sender_pwd (str): Пароль отправителя.
            for_who (str | list[str], optional): Список получающих. Defaults to "Personal_info_deleted"
        """

        self.sender = sender
        self.sender_pwd = sender_pwd
        self.for_who = for_who

        env = Environment(loader=FileSystemLoader("vac_hh/templates"))
        self.template = env.get_template("email_template.html")

    def send(
        self,
        sender: str,
        sender_pwd: str,
        for_who: str,
        text: str,
        subject: str,
    ) -> None:
        """Отправление письма

        Args:
            sender (str): Отправитель
            sender_pwd (str): Пароль отправитель
            for_who (str): Кому отправить
            text (str): Текст
            subject (str): Тема
        """

        email = Email(
            sender_params=Email.SenderParams(
                sender_email=sender, sender_password=sender_pwd
            ),
            email_data=Email.EmailData(subject=subject, body=text, is_html=True),
        )
        email.send(for_who)

    def send_message(
        self,
        text: Any,
        time_section: Optional[TimeSection] = None,
        level: AlertLevel = AlertLevel.message,
    ) -> None:
        """Отправка сообщения

        Args:
            text (Any): Текст
            time_section (Optional[TimeSection], optional): Временная штука. Defaults to None
            level (AlertLevel, optional): Степень алерта. Defaults to AlertLevel.message
        """

        text: str = str(text)

        if level is AlertLevel.message:
            subject = "📄 Статус"
        elif level is AlertLevel.warning:
            subject = "⚠️ Внимание"
        elif level is AlertLevel.critical:
            subject = "⛔ Программа умерла"
        else:
            raise ValueError("Неверно задан тип ошибки")

        text = f"<p>{subject}:<br/>{text}</p>"

        if time_section:
            text += f"TimeSection: {time_section}"

        try:
            self.send(self.sender, self.sender_pwd, self.for_who, text, subject)
        except Exception:
            pass

    def send_vacancy(self, stats: VacancyStatus) -> None:
        """Вызывает отправление письма со статусами базы данных Вакансий

        Args:
            stats (VacancyStatus): Статусы базы данных Вакансий
        """

        stats_dict = vars(stats)
        formatted_stats = {key: f"{value:,}" for key, value in stats_dict.items()}

        self.send(
            self.sender,
            self.sender_pwd,
            self.for_who,
            f"<span style='font-size: 25px;'>Данные актуальны на {datetime.now().strftime('%d-%m-%Y %H:%M')}</span><br/><br/>{self.template.render(formatted_stats)}",
            "Статусы базы данных Вакансий",
        )
