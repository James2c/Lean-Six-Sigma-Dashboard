from django.shortcuts import render, get_object_or_404, redirect
from .forms import ControlPlanForm, ProcessMeasurementForm
from projects.models import Project
from .models import ControlPlan, ProcessMeasurement, SubgroupMeasurement


def control_project_list(request):

    projects = Project.objects.all()

    context = {
        'projects': projects,
    }

    return render(
        request,
        'control/control_project_list.html',
        context
    )


def control_dashboard(request, project_id):

    project = get_object_or_404(Project, id=project_id)

    control_plans = ControlPlan.objects.filter(
        project=project
    )

    context = {
        'project': project,
        'control_plans': control_plans,

        'total_control_plans': control_plans.count(),

        'active_control_plans': control_plans.filter(
            status='Active'
        ).count(),

        'inactive_control_plans': control_plans.filter(
            status='Inactive'
        ).count(),
    }

    return render(
        request,
        'control/control_dashboard.html',
        context
    )


def control_plan_create(request, project_id):

    project = get_object_or_404(Project, id=project_id)

    if request.method == 'POST':
        form = ControlPlanForm(request.POST)

        if form.is_valid():
            control_plan = form.save(commit=False)
            control_plan.project = project
            control_plan.save()

            return redirect(
                'control:control_dashboard',
                project_id=project.id
            )

    else:
        form = ControlPlanForm()

    context = {
        'project': project,
        'form': form,
    }

    return render(
        request,
        'control/control_plan_form.html',
        context
    )


def control_plan_detail(request, project_id, plan_id):

    project = get_object_or_404(Project, id=project_id)

    control_plan = get_object_or_404(
        ControlPlan,
        id=plan_id,
        project=project
    )

    measurements = control_plan.measurements.all()

    total_measurements = measurements.count()

    latest_measurement = measurements.last()
    
    out_of_control_measurements = sum(
        1
        for measurement in measurements
        if (
            (
                control_plan.chart_type == 'P'
                and measurement.p_chart_status in [
                    'Above UCL',
                    'Below LCL',
                ]
            )
            or
            (
                control_plan.chart_type == 'I-MR'
                and (
                    measurement.imr_status in [
                        'Above UCL',
                        'Below LCL',
                    ]
                    or
                    measurement.mr_status in [
                        'Above UCL',
                        'Below LCL',
                    ]
                )
            )
        )
    )

    out_of_control_percentage = (
        (out_of_control_measurements / total_measurements) * 100
        if total_measurements > 0
        else 0
    )

    in_control_measurements = sum(
        1
        for measurement in measurements
        if (
            (
                control_plan.chart_type == 'P'
                and measurement.p_chart_status == 'In Control'
            )
            or
            (
                control_plan.chart_type == 'I-MR'
                and measurement.imr_status == 'In Control'
                and measurement.mr_status == 'In Control'
            )
        )
    )

    insufficient_data_measurements = (
        total_measurements
        - out_of_control_measurements
        - in_control_measurements
    )


    total_sample_size = sum(
        measurement.sample_size
        for measurement in measurements
    )

    total_defect_count = sum(
        measurement.defect_count
        for measurement in measurements
    )

    overall_defective_proportion = (
        total_defect_count / total_sample_size
        if total_sample_size > 0
        else 0
    )

    overall_defective_percentage = (
        overall_defective_proportion * 100
    )

    p_chart_data = []

    if control_plan.chart_type == 'P':

        for measurement in measurements:

            p_chart_data.append({
                'label': measurement.recorded_at.strftime('%b %d, %Y %H:%M'),
                'proportion': measurement.defective_proportion,
                'ucl': measurement.p_chart_ucl,
                'lcl': measurement.p_chart_lcl,
                'cl': overall_defective_proportion,
            })

    imr_chart_data = []

    if control_plan.chart_type == 'I-MR':

        for measurement in measurements:

            imr_chart_data.append({
                'label': measurement.recorded_at.strftime(
                    '%b %d, %Y %H:%M'
                ),

                'value': (
                    float(measurement.measured_value)
                    if measurement.measured_value is not None
                    else None
                ),

                'moving_range': measurement.moving_range,

                'imr_ucl': measurement.imr_ucl,
                'imr_lcl': measurement.imr_lcl,
                'imr_cl': measurement.imr_center_line,

                'mr_ucl': measurement.mr_ucl,
                'mr_lcl': measurement.mr_lcl,
                'mr_cl': measurement.mr_center_line,

                'imr_status': measurement.imr_status,
                'mr_status': measurement.mr_status,
            })

    xbar_chart_data = []
    r_chart_data = []

    if control_plan.chart_type == 'X-bar-R':

        for measurement in measurements:

            xbar_chart_data.append({
                'label': measurement.recorded_at.strftime(
                    '%b %d, %Y %H:%M'
                ),

                'value': (
                    float(measurement.subgroup_average)
                    if measurement.subgroup_average is not None
                    else None
                ),

                'ucl': (
                    float(measurement.xbar_ucl)
                    if measurement.xbar_ucl is not None
                    else None
                ),

                'lcl': (
                    float(measurement.xbar_lcl)
                    if measurement.xbar_lcl is not None
                    else None
                ),

                'cl': (
                    float(measurement.xbar_center_line)
                    if measurement.xbar_center_line is not None
                    else None
                ),

                'status': measurement.xbar_status,
            })

            r_chart_data.append({
                'label': measurement.recorded_at.strftime(
                    '%b %d, %Y %H:%M'
                ),

                'value': (
                    float(measurement.subgroup_range)
                    if measurement.subgroup_range is not None
                    else None
                ),

                'ucl': (
                    float(measurement.r_ucl)
                    if measurement.r_ucl is not None
                    else None
                ),

                'lcl': (
                    float(measurement.r_lcl)
                    if measurement.r_lcl is not None
                    else None
                ),

                'cl': (
                    float(measurement.r_center_line)
                    if measurement.r_center_line is not None
                    else None
                ),

                'status': measurement.r_status,
            })

    context = {
        'project': project,
        'control_plan': control_plan,
        'measurements': measurements,
        'total_measurements': total_measurements,
        'latest_measurement': latest_measurement,
        'latest_inspection': latest_measurement.recorded_at if latest_measurement else None,
        'total_sample_size': total_sample_size,
        'total_defect_count': total_defect_count,
        'overall_defective_proportion': overall_defective_proportion,
        'overall_defective_percentage': overall_defective_percentage,
        'out_of_control_measurements': out_of_control_measurements,
        'out_of_control_percentage': out_of_control_percentage,
        'in_control_measurements': in_control_measurements,
        'insufficient_data_measurements': insufficient_data_measurements,
        'p_chart_data': p_chart_data,
        'imr_chart_data': imr_chart_data,
        'xbar_chart_data': xbar_chart_data,
        'r_chart_data': r_chart_data,
    }


    return render(
        request,
        'control/control_plan_detail.html',
        context
    )


def control_plan_edit(request, project_id, plan_id):

    project = get_object_or_404(Project, id=project_id)

    control_plan = get_object_or_404(
        ControlPlan,
        id=plan_id,
        project=project
    )

    if request.method == 'POST':
        form = ControlPlanForm(
            request.POST,
            instance=control_plan
        )

        if form.is_valid():
            form.save()

            return redirect(
                'control:control_plan_detail',
                project_id=project.id,
                plan_id=control_plan.id
            )

    else:
        form = ControlPlanForm(instance=control_plan)

    context = {
        'project': project,
        'control_plan': control_plan,
        'form': form,
    }

    return render(
        request,
        'control/control_plan_form.html',
        context
    )


def control_plan_delete(request, project_id, plan_id):

    project = get_object_or_404(Project, id=project_id)

    control_plan = get_object_or_404(
        ControlPlan,
        id=plan_id,
        project=project
    )

    if request.method == 'POST':
        control_plan.delete()

        return redirect(
            'control:control_dashboard',
            project_id=project.id
        )

    context = {
        'project': project,
        'control_plan': control_plan,
    }

    return render(
        request,
        'control/control_plan_confirm_delete.html',
        context
    )


def measurement_create(request, project_id, plan_id):

    project = get_object_or_404(Project, id=project_id)

    control_plan = get_object_or_404(
        ControlPlan,
        id=plan_id,
        project=project
    )

    if request.method == 'POST':
        form = ProcessMeasurementForm(
            request.POST,
            control_plan=control_plan
        )

        if form.is_valid():
            measurement = form.save(commit=False)
            measurement.control_plan = control_plan
            measurement.save()

            if control_plan.chart_type == 'X-bar-R':

                readings = form.cleaned_data.get(
                    'parsed_subgroup_readings',
                    []
                )

                SubgroupMeasurement.objects.bulk_create([
                    SubgroupMeasurement(
                        process_measurement=measurement,
                        measured_value=reading
                    )
                    for reading in readings
                ])

            return redirect(
                'control:control_plan_detail',
                project_id=project.id,
                plan_id=control_plan.id
            )

    else:
        form = ProcessMeasurementForm(
            control_plan=control_plan
        )

    context = {
        'project': project,
        'control_plan': control_plan,
        'form': form,
    }

    return render(
        request,
        'control/measurement_form.html',
        context
    )


def measurement_edit(request, project_id, plan_id, measurement_id):

    project = get_object_or_404(Project, id=project_id)

    control_plan = get_object_or_404(
        ControlPlan,
        id=plan_id,
        project=project
    )

    measurement = get_object_or_404(
        ProcessMeasurement,
        id=measurement_id,
        control_plan=control_plan
    )

    if request.method == 'POST':
        form = ProcessMeasurementForm(
            request.POST,
            instance=measurement,
            control_plan=control_plan
        )

        if form.is_valid():
            measurement = form.save()

            if control_plan.chart_type == 'X-bar-R':

                measurement.subgroup_readings.all().delete()

                readings = form.cleaned_data.get(
                    'parsed_subgroup_readings',
                    []
                )

                SubgroupMeasurement.objects.bulk_create([
                    SubgroupMeasurement(
                        process_measurement=measurement,
                        measured_value=reading
                    )
                    for reading in readings
                ])

            return redirect(
                'control:control_plan_detail',
                project_id=project.id,
                plan_id=control_plan.id
            )

    else:
        form = ProcessMeasurementForm(
            instance=measurement,
            control_plan=control_plan
        )

    context = {
        'project': project,
        'control_plan': control_plan,
        'measurement': measurement,
        'form': form,
    }

    return render(
        request,
        'control/measurement_form.html',
        context
    )


def measurement_delete(request, project_id, plan_id, measurement_id):

    project = get_object_or_404(Project, id=project_id)

    control_plan = get_object_or_404(
        ControlPlan,
        id=plan_id,
        project=project
    )

    measurement = get_object_or_404(
        ProcessMeasurement,
        id=measurement_id,
        control_plan=control_plan
    )

    if request.method == 'POST':
        measurement.delete()

        return redirect(
            'control:control_plan_detail',
            project_id=project.id,
            plan_id=control_plan.id
        )

    context = {
        'project': project,
        'control_plan': control_plan,
        'measurement': measurement,
    }

    return render(
        request,
        'control/measurement_confirm_delete.html',
        context
    )