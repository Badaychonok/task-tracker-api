import django_filters
from django.db.models import Q
from django.utils import timezone

from .models import Task


class TaskFilter(django_filters.FilterSet):
    overdue = django_filters.BooleanFilter(method="filter_overdue")

    class Meta:
        model = Task
        fields = ["status", "priority", "category"]

    def filter_overdue(self, queryset, name, value):
        overdue = Q(deadline__lt=timezone.localdate()) & ~Q(status=Task.Status.DONE)
        if value:
            return queryset.filter(overdue)
        return queryset.exclude(overdue)
