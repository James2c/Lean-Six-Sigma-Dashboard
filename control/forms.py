from django import forms
from .models import ControlPlan, ProcessMeasurement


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

        return cleaned_data

