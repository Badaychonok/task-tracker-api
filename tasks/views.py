from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import TaskFilter
from .models import Category, Task
from .serializers import CategorySerializer, DailyStatsQuerySerializer, TaskSerializer


@extend_schema_view(
    list=extend_schema(summary="Список своих категорий"),
    create=extend_schema(summary="Создать категорию"),
    retrieve=extend_schema(summary="Посмотреть категорию"),
    partial_update=extend_schema(summary="Изменить категорию"),
    destroy=extend_schema(summary="Удалить категорию"),
)
@extend_schema(tags=["categories"])
class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    http_method_names = ["get", "post", "patch", "delete"]
    pagination_class = None
    filter_backends = []

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Category.objects.none()
        return Category.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@extend_schema_view(
    list=extend_schema(summary="Список своих задач"),
    create=extend_schema(summary="Создать задачу"),
    retrieve=extend_schema(summary="Посмотреть задачу"),
    partial_update=extend_schema(summary="Изменить задачу"),
    destroy=extend_schema(summary="Удалить задачу"),
)
@extend_schema(tags=["tasks"])
class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    http_method_names = ["get", "post", "patch", "delete"]
    filterset_class = TaskFilter
    search_fields = ["title", "description"]
    ordering_fields = ["deadline", "priority", "created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Task.objects.none()
        return Task.objects.filter(user=self.request.user).select_related("category")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SummaryStatsView(APIView):
    @extend_schema(
        tags=["stats"],
        summary="Общая статистика",
        responses=inline_serializer(
            name="SummaryStats",
            fields={
                "total": serializers.IntegerField(),
                "todo": serializers.IntegerField(),
                "in_progress": serializers.IntegerField(),
                "done": serializers.IntegerField(),
                "overdue": serializers.IntegerField(),
                "completion_rate": serializers.FloatField(),
            },
        ),
    )
    def get(self, request):
        today = timezone.localdate()
        stats = Task.objects.filter(user=request.user).aggregate(
            total=Count("id"),
            todo=Count("id", filter=Q(status=Task.Status.TODO)),
            in_progress=Count("id", filter=Q(status=Task.Status.IN_PROGRESS)),
            done=Count("id", filter=Q(status=Task.Status.DONE)),
            overdue=Count("id", filter=Q(deadline__lt=today) & ~Q(status=Task.Status.DONE)),
        )
        if stats["total"]:
            stats["completion_rate"] = round(stats["done"] / stats["total"] * 100, 1)
        else:
            stats["completion_rate"] = 0
        return Response(stats)


class DailyStatsView(APIView):
    @extend_schema(
        tags=["stats"],
        summary="Выполненные задачи по дням",
        parameters=[OpenApiParameter("days", int, description="Сколько дней показать, от 1 до 30, по умолчанию 7")],
        responses=inline_serializer(
            name="DailyStats",
            fields={
                "days": serializers.IntegerField(),
                "total_completed": serializers.IntegerField(),
                "results": inline_serializer(
                    name="DailyStatsItem",
                    fields={"date": serializers.DateField(), "completed": serializers.IntegerField()},
                    many=True,
                ),
            },
        ),
    )
    def get(self, request):
        query = DailyStatsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        days = query.validated_data["days"]

        today = timezone.localdate()
        start = today - timedelta(days=days - 1)

        rows = (
            Task.objects.filter(user=request.user, status=Task.Status.DONE, completed_at__date__gte=start)
            .annotate(day=TruncDate("completed_at"))
            .values("day")
            .annotate(completed=Count("id"))
        )
        counts = {row["day"]: row["completed"] for row in rows}

        results = []
        for i in range(days):
            day = start + timedelta(days=i)
            results.append({"date": day, "completed": counts.get(day, 0)})

        return Response({
            "days": days,
            "total_completed": sum(item["completed"] for item in results),
            "results": results,
        })
