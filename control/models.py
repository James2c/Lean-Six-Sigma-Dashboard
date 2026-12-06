from django.db import models
from projects.models import Project


class ControlPlan(models.Model):

    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]

    CHART_TYPE_CHOICES = [
        ('I-MR', 'Individuals & Moving Range'),
        ('X-bar-R', 'X-bar & R'),
        ('P', 'P Chart'),
        ('C', 'C Chart'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='control_plans'
    )

    process_step = models.CharField(max_length=200)
    characteristic = models.CharField(max_length=200)

    specification = models.TextField(blank=True)

    measurement_method = models.TextField()
    control_method = models.TextField()

    sample_size = models.PositiveIntegerField(default=1)
    inspection_frequency = models.CharField(max_length=150)

    responsible_person = models.CharField(max_length=150, blank=True)

    reaction_plan = models.TextField()

    chart_type = models.CharField(
        max_length=20,
        choices=CHART_TYPE_CHOICES,
        default='I-MR'
    )

    unit = models.CharField(max_length=50, blank=True)

    target_value = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True
    )

    lower_spec_limit = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True
    )

    upper_spec_limit = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Active'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['process_step', 'characteristic']

    def __str__(self):
        return f"{self.process_step} - {self.characteristic}"



class ProcessMeasurement(models.Model):

    control_plan = models.ForeignKey(
        ControlPlan,
        on_delete=models.CASCADE,
        related_name='measurements'
    )

    recorded_at = models.DateTimeField()

    measured_value = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True
    )

    sample_size = models.PositiveIntegerField(
        default=1
    )

    defect_count = models.PositiveIntegerField(
        default=0
    )

    notes = models.TextField(blank=True)

    recorded_by = models.CharField(
        max_length=150,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def defective_proportion(self):

        if self.sample_size == 0:
            return 0

        return self.defect_count / self.sample_size

    @property
    def defective_percentage(self):

        return self.defective_proportion * 100

    @property
    def p_chart_ucl(self):

        from math import sqrt

        measurements = self.control_plan.measurements.all()

        total_sample_size = sum(
            measurement.sample_size
            for measurement in measurements
        )

        total_defect_count = sum(
            measurement.defect_count
            for measurement in measurements
        )

        if total_sample_size == 0:
            return 0

        p_bar = total_defect_count / total_sample_size

        if self.sample_size == 0:
            return 0

        standard_error = sqrt(
            (p_bar * (1 - p_bar)) / self.sample_size
        )

        return min(1, p_bar + (3 * standard_error))

    @property
    def p_chart_lcl(self):

        from math import sqrt

        measurements = self.control_plan.measurements.all()

        total_sample_size = sum(
            measurement.sample_size
            for measurement in measurements
        )

        total_defect_count = sum(
            measurement.defect_count
            for measurement in measurements
        )

        if total_sample_size == 0:
            return 0

        p_bar = total_defect_count / total_sample_size

        if self.sample_size == 0:
            return 0

        standard_error = sqrt(
            (p_bar * (1 - p_bar)) / self.sample_size
        )

        return max(0, p_bar - (3 * standard_error))

    @property
    def p_chart_status(self):

        if self.defective_proportion > self.p_chart_ucl:
            return 'Above UCL'

        if self.defective_proportion < self.p_chart_lcl:
            return 'Below LCL'

        return 'In Control'

    class Meta:
        ordering = ['recorded_at']

    def __str__(self):
        return (
            f"{self.control_plan.process_step} - "
            f"{self.recorded_at:%Y-%m-%d %H:%M}"
        )
