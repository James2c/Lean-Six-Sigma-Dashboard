from django.contrib import admin
from django.urls import path, include
from core import views
from dmaic import urls as dmaic_urls
from performance import urls as performance_urls


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('projects/', include('projects.urls')),
    path('dmaic/', include(dmaic_urls)),
    path('performance/', include(performance_urls)),
    path('risk/', include('risk.urls')),
    path('fmea/', include('fmea.urls')),
    path('control/', include('control.urls')),
]