from django.contrib import admin
from django.db.models import F, ExpressionWrapper, DurationField
from django.db.models.functions import Now
from .models import Employee, Task

# ---------- Inline: show a given employee's tasks on the employee detail page ----------
class TaskInline(admin.TabularInline):
    model = Task
    extra = 1
    fields = ("title", "status", "due_date",)
    show_change_link = True
    # Admin uses ModelForm -> will call model.clean() and enforce the 5-pending rule


# ---------- Employee Admin ----------
@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "department", "joining_date", "pending_tasks")
    search_fields = ("name", "email")
    list_filter = ("department",)
    date_hierarchy = "joining_date"
    inlines = [TaskInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # Annotate pending task count for the list
        return qs.annotate(
            _pending_count=admin.models.Count("tasks", filter=admin.models.Q(tasks__status=Task.Status.PENDING), distinct=True)
        )

    def pending_tasks(self, obj):
        return obj._pending_count
    pending_tasks.short_description = "Pending Tasks"
    pending_tasks.admin_order_field = "_pending_count"


# ---------- Task Admin ----------
@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    # show employee and a calculated "days left"
    list_display = ("title", "employee", "status", "due_date", "days_left")
    list_select_related = ("employee",)
    search_fields = ("title",)                 # searchable by title
    list_filter = ("status",)                  # filterable by status
    date_hierarchy = "due_date"

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # Add a database annotation: due_date - NOW() (DurationField)
        return qs.annotate(
            _time_left=ExpressionWrapper(
                F("due_date") - Now(),
                output_field=DurationField()
            )
        )

    def days_left(self, obj):
        """
        Returns integer days until due date (negative if overdue).
        Uses the annotated timedelta from get_queryset for correctness & sortability.
        """
        if obj._time_left is None:
            return ""
        return obj._time_left.days
    days_left.short_description = "Days Left"
    days_left.admin_order_field = "_time_left"
