from datetime import datetime, time, timedelta
from decimal import Decimal

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from orders.models import Order, OrderItem, ReturnRequest
from products.models import ProductVariant

# Create your views here.

SALES_PERIODS = {
    "7": 7,
    "30": 30,
    "90": 90,
}
LOW_STOCK_THRESHOLD = 5


def dashboard_login(request):

    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard:home")

    error = None

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user and user.is_staff:
            login(request, user)
            return redirect('dashboard:home')

        error = "Invalid username or password"

    return render(
        request,
        "dashboard/auth/login.html",
        {"error" : error}
    )


def _sales_axis(max_daily_sales):
    if max_daily_sales <= 0:
        return Decimal("1.00"), [
            {"label": "₹0", "value": Decimal("0.00")}
            for _ in range(5)
        ]

    rough_step = max_daily_sales / 4
    magnitude = max(rough_step.adjusted(), -2)
    base = Decimal(10) ** magnitude
    normalized_step = rough_step / base
    multiplier = next(
        factor for factor in (1, 2, 5, 10) if factor >= normalized_step
    )
    step = base * multiplier
    scale = step * 4
    ticks = []
    for index in range(5):
        value = scale - step * index
        label = (
            f"₹{value:,.0f}"
            if value == value.to_integral_value()
            else f"₹{value:,.2f}"
        )
        ticks.append({"label": label, "value": value})
    return scale, ticks


@login_required
@user_passes_test(lambda u : u.is_staff)
def dashboard_home(request):
    period = request.GET.get("period", "30")
    if period not in SALES_PERIODS:
        period = "30"

    today = timezone.localdate()
    start_date = today - timedelta(days=SALES_PERIODS[period] - 1)
    current_timezone = timezone.get_current_timezone()
    start_at = timezone.make_aware(datetime.combine(start_date, time.min), current_timezone)
    end_at = timezone.make_aware(
        datetime.combine(today + timedelta(days=1), time.min),
        current_timezone,
    )

    sales_orders = Order.objects.filter(
        payment_status=Order.PaymentStatus.PAID,
        created_at__gte=start_at,
        created_at__lt=end_at,
    ).exclude(order_status=Order.OrderStatus.CANCELLED)

    sales_summary = sales_orders.aggregate(
        sales=Sum("grand_total"),
        order_count=Count("pk"),
    )
    total_sales = sales_summary["sales"] or Decimal("0.00")
    paid_order_count = sales_summary["order_count"]
    average_order_value = (
        (total_sales / paid_order_count).quantize(Decimal("0.01"))
        if paid_order_count
        else Decimal("0.00")
    )

    daily_sales = {
        row["day"]: row["sales"]
        for row in sales_orders.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(sales=Sum("grand_total"))
    }
    max_daily_sales = max(daily_sales.values(), default=Decimal("0.00"))
    chart_scale, sales_axis_ticks = _sales_axis(max_daily_sales)
    sales_chart = []
    for day_offset in range(SALES_PERIODS[period]):
        day = start_date + timedelta(days=day_offset)
        sales = daily_sales.get(day, Decimal("0.00"))
        height_percent = int((sales * 100 / chart_scale).quantize(Decimal("1")))
        sales_chart.append({
            "date": day,
            "sales": sales,
            "height_percent": height_percent,
            "show_label": day_offset in (0, SALES_PERIODS[period] - 1)
            or day.day in (1, 15),
        })

    top_products = (
        OrderItem.objects.filter(
            order__payment_status=Order.PaymentStatus.PAID,
            order__created_at__gte=start_at,
            order__created_at__lt=end_at,
        )
        .exclude(order__order_status=Order.OrderStatus.CANCELLED)
        .values("product_name")
        .annotate(
            units_sold=Sum("quantity"),
            sales=Sum("total_price"),
        )
        .order_by("-sales", "product_name")[:5]
    )

    orders_to_fulfill = Order.objects.filter(
        payment_status=Order.PaymentStatus.PAID,
        order_status__in=(
            Order.OrderStatus.CONFIRMED,
            Order.OrderStatus.PROCESSING,
        ),
    ).count()
    pending_payments = Order.objects.filter(
        payment_status__in=(
            Order.PaymentStatus.PENDING,
            Order.PaymentStatus.FAILED,
        ),
    ).exclude(order_status=Order.OrderStatus.CANCELLED).count()

    pending_cancellations = Order.objects.filter(
        order_status=Order.OrderStatus.CANCELLATION_REQUESTED,
    ).count()
    pending_returns = ReturnRequest.objects.filter(
        status=ReturnRequest.Status.PENDING,
    )
    pending_return_count = pending_returns.count()
    pending_return_requests = (
        pending_returns.select_related("order").order_by("-created_at")[:5]
    )

    low_stock_variants = ProductVariant.objects.filter(
        is_active=True,
        is_deleted=False,
        product__is_active=True,
        product__is_deleted=False,
        stock__lte=LOW_STOCK_THRESHOLD,
    ).select_related(
        "product", "size", "color"
    ).order_by("stock", "product__name", "size__name", "color__name")
    low_stock_count = low_stock_variants.count()

    context = {
        "period": period,
        "period_days": SALES_PERIODS[period],
        "chart_start_date": start_date,
        "chart_end_date": today,
        "sales_periods": (
            ("7", "Last 7 days"),
            ("30", "Last 30 days"),
            ("90", "Last 90 days"),
        ),
        "total_sales": total_sales,
        "paid_order_count": paid_order_count,
        "average_order_value": average_order_value,
        "sales_chart": sales_chart,
        "sales_axis_ticks": sales_axis_ticks,
        "has_sales_chart_data": max_daily_sales > 0,
        "top_products": top_products,
        "recent_orders": Order.objects.order_by("-created_at")[:8],
        "orders_to_fulfill": orders_to_fulfill,
        "pending_payments": pending_payments,
        "pending_cancellations": pending_cancellations,
        "pending_return_count": pending_return_count,
        "pending_return_requests": pending_return_requests,
        "low_stock_count": low_stock_count,
        "low_stock_threshold": LOW_STOCK_THRESHOLD,
        "low_stock_variants": low_stock_variants[:6],
    }
    return render(
        request,
        "dashboard/dashboard/index.html",
        context
    )

@login_required
def dashboard_logout(request):
    logout(request)
    return redirect('dashboard:login')