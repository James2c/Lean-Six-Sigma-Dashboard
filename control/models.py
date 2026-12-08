from django.db import models
from projects.models import Project
from decimal import Decimal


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


    @property
    def moving_range(self):

        measurements = list(
            self.control_plan.measurements.order_by('recorded_at', 'id')
        )

        if len(measurements) < 2:
            return None

        for index, measurement in enumerate(measurements):

            if measurement.id == self.id:

                if index == 0:
                    return None

                previous_measurement = measurements[index - 1]

                if (
                    measurement.measured_value is None
                    or previous_measurement.measured_value is None
                ):
                    return None

                return abs(
                    float(measurement.measured_value)
                    - float(previous_measurement.measured_value)
                )

        return None

    @property
    def imr_center_line(self):

        measurements = self.control_plan.measurements.all()

        values = [
            float(measurement.measured_value)
            for measurement in measurements
            if measurement.measured_value is not None
        ]

        if not values:
            return None

        return sum(values) / len(values)

    @property
    def imr_average_moving_range(self):

        measurements = list(
            self.control_plan.measurements.order_by('recorded_at', 'id')
        )

        moving_ranges = []

        for index in range(1, len(measurements)):

            previous_value = measurements[index - 1].measured_value
            current_value = measurements[index].measured_value

            if previous_value is None or current_value is None:
                continue

            moving_ranges.append(
                abs(float(current_value) - float(previous_value))
            )

        if not moving_ranges:
            return None

        return sum(moving_ranges) / len(moving_ranges)

    @property
    def imr_ucl(self):

        average_moving_range = self.imr_average_moving_range

        if average_moving_range is None:
            return None

        return self.imr_center_line + (
            2.66 * average_moving_range
        )

    @property
    def imr_lcl(self):

        average_moving_range = self.imr_average_moving_range

        if average_moving_range is None:
            return None

        return self.imr_center_line - (
            2.66 * average_moving_range
        )

    @property
    def mr_center_line(self):

        return self.imr_average_moving_range

    @property
    def mr_ucl(self):

        average_moving_range = self.imr_average_moving_range

        if average_moving_range is None:
            return None

        return 3.267 * average_moving_range

    @property
    def mr_lcl(self):

        if self.imr_average_moving_range is None:
            return None

        return 0

    @property
    def imr_status(self):

        if self.measured_value is None:
            return 'Insufficient Data'

        if self.imr_ucl is None or self.imr_lcl is None:
            return 'Insufficient Data'

        value = float(self.measured_value)

        if value > self.imr_ucl:
            return 'Above UCL'

        if value < self.imr_lcl:
            return 'Below LCL'

        return 'In Control'

    @property
    def mr_status(self):

        moving_range = self.moving_range

        if moving_range is None or self.mr_ucl is None:
            return 'Insufficient Data'

        if moving_range > self.mr_ucl:
            return 'Above UCL'

        if moving_range < self.mr_lcl:
            return 'Below LCL'

        return 'In Control'

    @property
    def subgroup_values(self):

        return [
            reading.measured_value
            for reading in self.subgroup_readings.all()
        ]

    @property
    def subgroup_average(self):

        values = self.subgroup_values

        if not values:
            return None

        return sum(values, Decimal('0')) / Decimal(len(values))

    @property
    def subgroup_range(self):

        values = self.subgroup_values

        if not values:
            return None

        return max(values) - min(values)

    @property
    def subgroup_count(self):

        return self.subgroup_readings.count()


    @property
    def xbar_center_line(self):

        measurements = self.control_plan.measurements.all()

        averages = [
            measurement.subgroup_average
            for measurement in measurements
            if measurement.subgroup_average is not None
        ]

        if not averages:
            return None

        return sum(averages, Decimal('0')) / Decimal(len(averages))

    @property
    def r_center_line(self):

        measurements = self.control_plan.measurements.all()

        ranges = [
            measurement.subgroup_range
            for measurement in measurements
            if measurement.subgroup_range is not None
        ]

        if not ranges:
            return None

        return sum(ranges, Decimal('0')) / Decimal(len(ranges))

    @property
    def xbar_control_constants(self):

        constants = {
            2: ('1.880', '0.000', '3.267'),
            3: ('1.023', '0.000', '2.574'),
            4: ('0.729', '0.000', '2.282'),
            5: ('0.577', '0.000', '2.114'),
            6: ('0.483', '0.000', '2.004'),
            7: ('0.419', '0.076', '1.924'),
            8: ('0.373', '0.136', '1.864'),
            9: ('0.337', '0.184', '1.816'),
            10: ('0.308', '0.223', '1.777'),
        }

        return {
            size: tuple(Decimal(value) for value in values)
            for size, values in constants.items()
        }

    @property
    def xbar_ucl(self):

        constants = self.xbar_control_constants
        center_line = self.xbar_center_line
        r_bar = self.r_center_line

        if constants is None or center_line is None or r_bar is None:
            return None

        subgroup_constants = constants.get(self.control_plan.sample_size)

        if subgroup_constants is None:
            return None

        a2, _, _ = subgroup_constants

        return center_line + (a2 * r_bar)

    @property
    def xbar_lcl(self):

        constants = self.xbar_control_constants
        center_line = self.xbar_center_line
        r_bar = self.r_center_line

        if constants is None or center_line is None or r_bar is None:
            return None

        subgroup_constants = constants.get(self.control_plan.sample_size)

        if subgroup_constants is None:
            return None

        a2, _, _ = subgroup_constants

        return center_line - (a2 * r_bar)

    @property
    def r_ucl(self):

        constants = self.xbar_control_constants
        r_bar = self.r_center_line

        if constants is None or r_bar is None:
            return None

        subgroup_constants = constants.get(self.control_plan.sample_size)

        if subgroup_constants is None:
            return None

        _, _, d4 = subgroup_constants

        return d4 * r_bar

    @property
    def r_lcl(self):

        constants = self.xbar_control_constants
        r_bar = self.r_center_line

        if constants is None or r_bar is None:
            return None

        subgroup_constants = constants.get(self.control_plan.sample_size)

        if subgroup_constants is None:
            return None

        _, d3, _ = subgroup_constants

        return d3 * r_bar


    @property
    def xbar_status(self):

        average = self.subgroup_average
        ucl = self.xbar_ucl
        lcl = self.xbar_lcl

        if average is None or ucl is None or lcl is None:
            return 'Insufficient Data'

        if average > ucl:
            return 'Above UCL'

        if average < lcl:
            return 'Below LCL'

        return 'In Control'

    @property
    def r_status(self):

        subgroup_range = self.subgroup_range
        ucl = self.r_ucl
        lcl = self.r_lcl

        if subgroup_range is None or ucl is None or lcl is None:
            return 'Insufficient Data'

        if subgroup_range > ucl:
            return 'Above UCL'

        if subgroup_range < lcl:
            return 'Below LCL'

        return 'In Control'


    class Meta:
        ordering = ['recorded_at']

    def __str__(self):
        return (
            f"{self.control_plan.process_step} - "
            f"{self.recorded_at:%Y-%m-%d %H:%M}"
        )



class SubgroupMeasurement(models.Model):

    process_measurement = models.ForeignKey(
        ProcessMeasurement,
        on_delete=models.CASCADE,
        related_name='subgroup_readings'
    )

    measured_value = models.DecimalField(
        max_digits=12,
        decimal_places=4
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return (
            f"{self.process_measurement} - "
            f"Reading: {self.measured_value}"
        )

