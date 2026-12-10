from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import render
from django.utils import timezone

from crm.models import Activity, Deal, Lead
from store.models import Order


@staff_member_required
def agent_dashboard(request):
    status_counts = dict(
        Order.objects.values("status")
        .annotate(count=Count("pk"))
        .values_list("status", "count")
    )
    return render(
        request,
        "crm/agent_dashboard.html",
        {
            "status_counts": status_counts,
            "pending_orders": status_counts.get("pending", 0),
            "follow_up_orders": status_counts.get("follow_up", 0),
            "no_response_orders": status_counts.get("no_response", 0),
            "open_leads": Lead.objects.exclude(status__in=("converted", "lost")).count(),
            "open_deals": Deal.objects.exclude(stage__in=("won", "lost")).count(),
            "overdue_activities": Activity.objects.filter(
                completed_at__isnull=True,
                due_at__lte=timezone.now(),
            ).count(),
            "recent_orders": Order.objects.exclude(status="cancelled")
            .select_related("assigned_agent")
            .order_by("-created_at", "-pk")[:10],
        },
    )


ORDER_STATUS_TABS = [
    ("all", "All Order", None),
    ("pending", "Pending", "pending"),
    ("incomplete", "Incomplete", "incomplete"),
    ("good_no_response", "Good But No Response", "good_no_response"),
    ("no_response", "No Response", "no_response"),
    ("advance_required", "Advance Required", "advance_required"),
    ("hold", "Hold", "hold"),
    ("awaiting_stock", "Awaiting Stock", "awaiting_stock"),
    ("pre_order", "Pre Order", "pre_order"),
    ("confirmed", "Confirm", "confirmed"),
    ("cancelled", "Cancelled", "cancelled"),
]


@staff_member_required
def agent_orders(request):
    active_tab = request.GET.get("tab", "all")
    search = request.GET.get("q", "").strip()
    orders = Order.objects.select_related("assigned_agent").all()

    tab_status = next(
        (status for tab, _label, status in ORDER_STATUS_TABS if tab == active_tab),
        None,
    )
    if tab_status:
        orders = orders.filter(status=tab_status)
    if search:
        orders = orders.filter(
            Q(public_reference__icontains=search)
            | Q(customer_name__icontains=search)
            | Q(phone_e164__icontains=search)
            | Q(email__icontains=search)
        )

    status_counts = dict(
        Order.objects.values("status")
        .annotate(count=Count("pk"))
        .values_list("status", "count")
    )
    total_orders = sum(status_counts.values())
    tabs = [
        {
            "key": key,
            "label": label,
            "count": total_orders if status is None else status_counts.get(status, 0),
            "active": key == active_tab,
        }
        for key, label, status in ORDER_STATUS_TABS
    ]
    page = Paginator(
        orders.select_related("assigned_agent")
        .prefetch_related("items")
        .order_by("-created_at", "-pk"),
        50,
    ).get_page(request.GET.get("page"))
    return render(
        request,
        "crm/agent_orders.html",
        {
            "tabs": tabs,
            "active_tab": active_tab,
            "search": search,
            "orders": page,
        },
    )
