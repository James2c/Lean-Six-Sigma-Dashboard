from decimal import Decimal
from django import forms
from .models import ControlPlan, ProcessMeasurement, SubgroupMeasurement


class ControlPlanForm(forms.ModelForm):

    class Meta:
        model = ControlPlan

        fields = [
            'process_step',
            'characteristic',
            'specification',
            'measurement_method',
            'control_method',
            'sample_size',
            'inspection_frequency',
            'responsible_person',
            'reaction_plan',
            'chart_type',
            'unit',
            'target_value',
            'lower_spec_limit',
            'upper_spec_limit',
            'status',
        ]

        widgets = {
            'process_step': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'characteristic': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'specification': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'measurement_method': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'control_method': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'sample_size': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 1}
            ),
            'inspection_frequency': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'responsible_person': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'reaction_plan': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'chart_type': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'unit': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'target_value': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.0001'}
            ),
            'lower_spec_limit': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.0001'}
            ),
            'upper_spec_limit': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.0001'}
            ),
            'status': forms.Select(
                attrs={'class': 'form-select'}
            ),
        }


class ProcessMeasurementForm(forms.ModelForm):

    subgroup_readings = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Example: 10.1, 10.3, 10.2, 10.4, 10.0',
            }
        ),
        help_text='Enter individual readings separated by commas.'
    )

    class Meta:
        model = ProcessMeasurement

        fields = [
            'recorded_at',
            'measured_value',
            'sample_size',
            'defect_count',
            'recorded_by',
            'notes',
        ]

        widgets = {
            'recorded_at': forms.DateTimeInput(
                attrs={
                    'class': 'form-control',
                    'type': 'datetime-local',
                }
            ),
            'measured_value': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.0001',
                }
            ),
            'sample_size': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': 1,
                }
            ),
            'defect_count': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': 0,
                }
            ),
            'recorded_by': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'notes': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        self.control_plan = kwargs.pop('control_plan', None)

        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:

            self.fields['subgroup_readings'].initial = ', '.join(
                str(reading.measured_value)
                for reading in self.instance.subgroup_readings.all()
            )


    def clean(self):

        cleaned_data = super().clean()

        sample_size = cleaned_data.get('sample_size')
        measured_value = cleaned_data.get('measured_value')

        if sample_size is not None and sample_size < 1:
            self.add_error(
                'sample_size',
                'Sample size must be at least 1.'
            )

        # I-MR Chart validation
        if (
            self.control_plan
            and self.control_plan.chart_type == 'I-MR'
            and measured_value is None
        ):
            self.add_error(
                'measured_value',
                'A measurement value is required for an I-MR Chart.'
            )

        # P Chart validation
        defect_count = cleaned_data.get('defect_count')

        if (
            self.control_plan
            and self.control_plan.chart_type == 'P'
            and sample_size is not None
            and defect_count is not None
            and defect_count > sample_size
        ):
            self.add_error(
                'defect_count',
                'Defect count cannot exceed the sample size for a P Chart.'
            )

        # X-bar & R Chart validation
        if (
            self.control_plan
            and self.control_plan.chart_type == 'X-bar-R'
        ):

            raw_readings = cleaned_data.get('subgroup_readings', '')

            if not raw_readings.strip():

                self.add_error(
                    'subgroup_readings',
                    'Individual readings are required for an X-bar & R Chart.'
                )

            else:

                try:

                    readings = [
                        Decimal(value.strip())
                        for value in raw_readings.split(',')
                        if value.strip()
                    ]

                    if not all(value.is_finite() for value in readings):

                        self.add_error(
                            'subgroup_readings',
                            'All readings must be valid finite numbers.'
                        )

                        return cleaned_data

                    if len(readings) < 2:
                        self.add_error(
                            'subgroup_readings',
                            'At least two individual readings are required.'
                        )

                    elif len(readings) != self.control_plan.sample_size:
                        self.add_error(
                            'subgroup_readings',
                            f'Exactly {self.control_plan.sample_size} readings are required.'
                        )

                    else:
                        cleaned_data['parsed_subgroup_readings'] = readings

                except ValueError:

                    self.add_error(
                        'subgroup_readings',
                        'Please enter valid numeric readings separated by commas.'
                    )

        return cleaned_data
