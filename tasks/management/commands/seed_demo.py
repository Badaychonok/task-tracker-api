from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from tasks.models import Category, Task

User = get_user_model()

TASKS = [
    ("Повторить тему ORM", "Учёба", Task.Status.DONE, 3, -5, 4),
    ("Сделать домашку по DRF", "Учёба", Task.Status.DONE, 3, -3, 2),
    ("Прочитать про JWT и токены", "Учёба", Task.Status.IN_PROGRESS, 2, 3, None),
    ("Подготовиться к защите диплома", "Учёба", Task.Status.TODO, 3, 7, None),
    ("Написать отчёт за неделю", "Работа", Task.Status.DONE, 2, -2, 1),
    ("Созвон с командой", "Работа", Task.Status.DONE, 1, -1, 0),
    ("Обновить резюме", "Работа", Task.Status.IN_PROGRESS, 2, 2, None),
    ("Отправить 5 откликов", "Работа", Task.Status.TODO, 3, -2, None),
    ("Пробежка 5 км", "Спорт", Task.Status.DONE, 1, 0, 0),
    ("Записаться в зал", "Спорт", Task.Status.TODO, 1, -1, None),
    ("Купить продукты", None, Task.Status.TODO, 2, None, None),
    ("Разобрать почту", None, Task.Status.IN_PROGRESS, 1, None, None),
]


class Command(BaseCommand):
    help = "Создаёт тестового пользователя с категориями и задачами"

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument("--password", required=True)

    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(username=options["username"])
        user.set_password(options["password"])
        user.save()

        user.tasks.all().delete()
        user.categories.all().delete()

        today = timezone.localdate()
        now = timezone.now()
        categories = {}
        for name in ["Учёба", "Работа", "Спорт"]:
            categories[name] = Category.objects.create(user=user, name=name)

        for title, category, status, priority, deadline_shift, done_days_ago in TASKS:
            task = Task.objects.create(
                user=user,
                title=title,
                category=categories.get(category),
                status=status,
                priority=priority,
                deadline=today + timedelta(days=deadline_shift) if deadline_shift is not None else None,
            )
            if done_days_ago is not None:
                Task.objects.filter(pk=task.pk).update(completed_at=now - timedelta(days=done_days_ago))

        self.stdout.write(self.style.SUCCESS(f"Пользователь {user.username}: {user.tasks.count()} задач"))
