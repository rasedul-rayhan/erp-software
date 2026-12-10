from datetime import date

from django import template
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from store.models import Order


register = template.Library()


@register.simple_tag(takes_context=True)
def dashboard_stats(context):
    request = context["request"]
    raw_start_date = request.GET.get("start_date", "").strip()
    raw_end_date = request.GET.get("end_date", "").strip()
    start_date = None
    end_date = None
    date_error = ""

    try:
        if raw_start_date:
            start_date = date.fromisoformat(raw_start_date)
            if start_date.isoformat() != raw_start_date:
                raise ValueError
        if raw_end_date:
            end_date = date.fromisoformat(raw_end_date)
            if end_date.isoformat() != raw_end_date:
                raise ValueError
        if start_date and end_date and start_date > end_date:
            date_error = "The start date must be on or before the end date."
    except ValueError:
        date_error = "Enter valid dates to filter orders."

    orders = Order.objects.all()
    if date_error:
        orders = orders.none()
    else:
        if start_date:
            orders = orders.filter(created_at__date__gte=start_date)
        if end_date:
            orders = orders.filter(created_at__date__lte=end_date)

    sales_value = (
        orders.exclude(status="cancelled")
        .aggregate(total=Sum("total_paisa"))["total"]
        or 0
    )
    daily_breakdown = [
        {
            "date": row["day"],
            "order_count": row["order_count"],
            "sales_value": f"৳{(row['sales_paisa'] or 0) // 100:,}",
        }
        for row in (
            orders.annotate(
                day=TruncDate(
                    "created_at",
                    tzinfo=timezone.get_current_timezone(),
                )
            )
            .values("day")
            .annotate(
                order_count=Count("pk"),
                sales_paisa=Sum("total_paisa", filter=~Q(status="cancelled")),
            )
            .order_by("-day")
        )
    ]
    recent_orders = orders.order_by("-created_at")[:5]
    return {
        "sales_value": f"৳{sales_value // 100:,}",
        "total_orders": orders.count(),
        "pending_orders": orders.filter(status="pending").count(),
        "processing_orders": orders.filter(
            status__in=("confirmed", "processing", "shipped")
        ).count(),
        "delivered_orders": orders.filter(status="delivered").count(),
        "start_date": raw_start_date,
        "end_date": raw_end_date,
        "has_date_filter": bool(raw_start_date or raw_end_date),
        "date_error": date_error,
        "daily_breakdown": daily_breakdown,
        "recent_orders": [
            {
                "pk": order.pk,
                "reference": order.public_reference,
                "customer": order.customer_name,
                "status": order.get_status_display(),
                "total": f"৳{order.total_paisa // 100:,}",
                "created_at": order.created_at,
            }
            for order in recent_orders
        ],
    }
