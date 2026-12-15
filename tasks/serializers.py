from django.utils import timezone
from rest_framework import serializers

from .models import Category, Task


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "created_at"]

    def validate_name(self, value):
        user = self.context["request"].user
        categories = Category.objects.filter(user=user, name=value)
        if self.instance is not None:
            categories = categories.exclude(pk=self.instance.pk)
        if categories.exists():
            raise serializers.ValidationError("Такая категория у вас уже есть")
        return value


class TaskSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), required=False, allow_null=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "category",
            "status",
            "priority",
            "deadline",
            "is_overdue",
            "created_at",
            "updated_at",
            "completed_at",
        ]
        read_only_fields = ["created_at", "updated_at", "completed_at"]

    def validate_category(self, value):
        if value is not None and value.user != self.context["request"].user:
            raise serializers.ValidationError("Категория не найдена")
        return value

    def validate_deadline(self, value):
        if value is not None and value < timezone.localdate():
            raise serializers.ValidationError("Дедлайн не может быть в прошлом")
        return value


class DailyStatsQuerySerializer(serializers.Serializer):
    days = serializers.IntegerField(min_value=1, max_value=30, default=7)
