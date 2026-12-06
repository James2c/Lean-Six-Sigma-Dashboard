from django.contrib import admin
from .models import ControlPlan, ProcessMeasurement


@admin.register(ControlPlan)
class ControlPlanAdmin(admin.ModelAdmin):

    list_display = (
        'project',
        'process_step',
        'characteristic',
        'chart_type',
        'inspection_frequency',
        'status',
    )

    list_filter = (
        'project',
        'chart_type',
        'status',
    )

    search_fields = (
        'process_step',
        'characteristic',
        'responsible_person',
        'reaction_plan',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )


@admin.register(ProcessMeasurement)
class ProcessMeasurementAdmin(admin.ModelAdmin):

    list_display = (
        'control_plan',
        'recorded_at',
        'measured_value',
        'sample_size',
        'defect_count',
        'recorded_by',
    )

    list_filter = (
        'control_plan',
        'recorded_at',
    )

    search_fields = (
        'control_plan__process_step',
        'control_plan__characteristic',
        'recorded_by',
        'notes',
    )

    readonly_fields = (
        'created_at',
    )

    date_hierarchy = 'recorded_at'