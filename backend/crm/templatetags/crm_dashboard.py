from django import template
from django.db.models import Sum
from django.utils import timezone

from crm.models import Activity, Deal, Lead


register = template.Library()


@register.simple_tag
def crm_stats():
    open_deals = Deal.objects.exclude(stage__in=("won", "lost"))
    pipeline_value = open_deals.aggregate(total=Sum("amount_paisa"))["total"] or 0
    return {
        "open_leads": Lead.objects.exclude(status__in=("converted", "lost")).count(),
        "open_deals": open_deals.count(),
        "pipeline_value": f"৳{pipeline_value // 100:,}",
        "overdue_activities": Activity.objects.filter(
            completed_at__isnull=True,
            due_at__lt=timezone.now(),
        ).count(),
        "upcoming_activities": Activity.objects.filter(
            completed_at__isnull=True,
            due_at__gte=timezone.now(),
        ).count(),
    }
