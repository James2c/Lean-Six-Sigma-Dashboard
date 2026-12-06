from django.urls import path
from . import views

app_name = 'control'

urlpatterns = [

    path(
        'projects/',
        views.control_project_list,
        name='control_project_list'
    ),

    path(
        'projects/<int:project_id>/',
        views.control_dashboard,
        name='control_dashboard'
    ),

    path(
        'projects/<int:project_id>/plans/create/',
        views.control_plan_create,
        name='control_plan_create'
    ),

    path(
        'projects/<int:project_id>/plans/<int:plan_id>/',
        views.control_plan_detail,
        name='control_plan_detail'
    ),

    path(
        'projects/<int:project_id>/plans/<int:plan_id>/edit/',
        views.control_plan_edit,
        name='control_plan_edit'
    ),

    path(
        'projects/<int:project_id>/plans/<int:plan_id>/delete/',
        views.control_plan_delete,
        name='control_plan_delete'
    ),

    path(
        'projects/<int:project_id>/plans/<int:plan_id>/measurements/create/',
        views.measurement_create,
        name='measurement_create'
    ),

    path(
        'projects/<int:project_id>/plans/<int:plan_id>/measurements/<int:measurement_id>/edit/',
        views.measurement_edit,
        name='measurement_edit'
    ),

    path(
        'projects/<int:project_id>/plans/<int:plan_id>/measurements/<int:measurement_id>/delete/',
        views.measurement_delete,
        name='measurement_delete'
    ),

]