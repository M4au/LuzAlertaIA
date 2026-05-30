from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("registro/", views.registro, name="registro"),
    path("perfil/", views.perfil, name="perfil"),
    path("reportes/nuevo/", views.crear_reporte, name="crear_reporte"),
    path("reportes/rapido/<str:tipo>/", views.reporte_rapido, name="reporte_rapido"),
    path("predicciones/recalcular/", views.recalcular_predicciones, name="recalcular_predicciones"),
    path("etl/", views.carga_etl, name="carga_etl"),
    path("etl/plantilla/", views.descargar_plantilla_csv, name="descargar_plantilla_csv"),
]
