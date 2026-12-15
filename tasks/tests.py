from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Category, Task

User = get_user_model()


class TaskTrackerTests(APITestCase):
    def setUp(self):
        self.anna = User.objects.create_user(username="anna", password="StrongPass123")
        self.bobur = User.objects.create_user(username="bobur", password="StrongPass123")
        self.login(self.anna)

    def login(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_register_login_logout(self):
        self.client.credentials()
        response = self.client.post("/api/auth/register/", {"username": "new", "email": "new@mail.uz", "password": "StrongPass123"})
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        self.assertNotEqual(User.objects.get(username="new").password, "StrongPass123")

        response = self.client.post("/api/auth/register/", {"username": "simple", "password": "12345"})
        self.assertEqual(response.status_code, 400)

        response = self.client.post("/api/auth/login/", {"username": "new", "password": "wrong"})
        self.assertEqual(response.status_code, 400)

        response = self.client.post("/api/auth/login/", {"username": "new", "password": "StrongPass123"})
        self.assertEqual(response.status_code, 200)
        token = response.data["token"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(self.client.get("/api/auth/me/").data["username"], "new")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_no_token_returns_401(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/tasks/").status_code, 401)

    def test_other_user_gets_404(self):
        task = Task.objects.create(user=self.anna, title="Задача Анны")
        self.login(self.bobur)
        self.assertEqual(self.client.get(f"/api/tasks/{task.id}/").status_code, 404)
        self.assertEqual(self.client.get("/api/tasks/").data["count"], 0)

    def test_duplicate_category_returns_400(self):
        self.assertEqual(self.client.post("/api/categories/", {"name": "Учёба"}).status_code, 201)
        self.assertEqual(self.client.post("/api/categories/", {"name": "Учёба"}).status_code, 400)

    def test_foreign_category_returns_400(self):
        category = Category.objects.create(user=self.bobur, name="Работа")
        response = self.client.post("/api/tasks/", {"title": "Отчёт", "category": category.id})
        self.assertEqual(response.status_code, 400)

    def test_empty_title_and_past_deadline_return_400(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        self.assertEqual(self.client.post("/api/tasks/", {"title": ""}).status_code, 400)
        self.assertEqual(self.client.post("/api/tasks/", {"title": "Отчёт", "deadline": yesterday}).status_code, 400)

    def test_completed_at_set_and_cleared(self):
        task = Task.objects.create(user=self.anna, title="Отчёт")
        response = self.client.patch(f"/api/tasks/{task.id}/", {"status": "done"})
        self.assertIsNotNone(response.data["completed_at"])
        response = self.client.patch(f"/api/tasks/{task.id}/", {"status": "todo"})
        self.assertIsNone(response.data["completed_at"])

    def test_client_cannot_set_completed_at(self):
        response = self.client.post("/api/tasks/", {"title": "Отчёт", "completed_at": "2027-01-01T10:00:00Z"})
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.data["completed_at"])

    def test_overdue_task_can_be_done(self):
        task = Task.objects.create(user=self.anna, title="Старая", deadline=timezone.localdate() - timedelta(days=3))
        self.assertTrue(self.client.get(f"/api/tasks/{task.id}/").data["is_overdue"])
        response = self.client.patch(f"/api/tasks/{task.id}/", {"status": "done"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_overdue"])

    def test_tasks_stay_after_category_deleted(self):
        category = Category.objects.create(user=self.anna, name="Спорт")
        task = Task.objects.create(user=self.anna, title="Бег", category=category)
        self.assertEqual(self.client.delete(f"/api/categories/{category.id}/").status_code, 204)
        task.refresh_from_db()
        self.assertIsNone(task.category)

    def test_filter_search_ordering_together(self):
        Task.objects.create(user=self.anna, title="Отчёт по работе", priority=1)
        Task.objects.create(user=self.anna, title="Отчёт по учёбе", priority=3)
        Task.objects.create(user=self.anna, title="Отчёт готов", priority=3, status="done")
        Task.objects.create(user=self.anna, title="Спорт", priority=3)
        response = self.client.get("/api/tasks/", {"status": "todo", "search": "Отчёт", "ordering": "-priority"})
        titles = [task["title"] for task in response.data["results"]]
        self.assertEqual(titles, ["Отчёт по учёбе", "Отчёт по работе"])

    def test_overdue_filter(self):
        today = timezone.localdate()
        Task.objects.create(user=self.anna, title="Просрочена", deadline=today - timedelta(days=1))
        Task.objects.create(user=self.anna, title="Сегодня", deadline=today)
        Task.objects.create(user=self.anna, title="Сделана", deadline=today - timedelta(days=1), status="done")
        response = self.client.get("/api/tasks/", {"overdue": "true"})
        self.assertEqual([task["title"] for task in response.data["results"]], ["Просрочена"])

    def test_pagination_10_per_page(self):
        for i in range(12):
            Task.objects.create(user=self.anna, title=f"Задача {i}")
        response = self.client.get("/api/tasks/")
        self.assertEqual(response.data["count"], 12)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertEqual(len(self.client.get("/api/tasks/", {"page": 2}).data["results"]), 2)

    def test_summary_for_new_user(self):
        response = self.client.get("/api/stats/summary/")
        self.assertEqual(response.data, {"total": 0, "todo": 0, "in_progress": 0, "done": 0, "overdue": 0, "completion_rate": 0})

    def test_summary_counts(self):
        Task.objects.create(user=self.anna, title="1")
        Task.objects.create(user=self.anna, title="2", status="in_progress")
        Task.objects.create(user=self.anna, title="3", status="done")
        Task.objects.create(user=self.anna, title="4", deadline=timezone.localdate() - timedelta(days=2))
        Task.objects.create(user=self.bobur, title="чужая", status="done")
        response = self.client.get("/api/stats/summary/")
        self.assertEqual(response.data, {"total": 4, "todo": 2, "in_progress": 1, "done": 1, "overdue": 1, "completion_rate": 25.0})

    def test_daily_stats(self):
        response = self.client.get("/api/stats/daily/")
        self.assertEqual(response.data["days"], 7)
        self.assertEqual(len(response.data["results"]), 7)
        self.assertEqual(response.data["results"][-1]["date"], timezone.localdate())

        Task.objects.create(user=self.anna, title="Сделано", status="done")
        response = self.client.get("/api/stats/daily/", {"days": 3})
        self.assertEqual(response.data["total_completed"], 1)
        self.assertEqual(response.data["results"][-1]["completed"], 1)

        self.assertEqual(self.client.get("/api/stats/daily/", {"days": 0}).status_code, 400)
        self.assertEqual(self.client.get("/api/stats/daily/", {"days": 31}).status_code, 400)
        self.assertEqual(self.client.get("/api/stats/daily/", {"days": "abc"}).status_code, 400)
