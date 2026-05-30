from django.contrib import admin

from .models import CronogramaOficial, PerfilUsuario, Prediccion, ReporteCiudadano, SectorElectrico


@admin.register(SectorElectrico)
class SectorElectricoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "provincia", "canton", "subestacion")
    search_fields = ("nombre", "provincia", "canton", "subestacion")


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "rol", "sector", "telefono")
    list_filter = ("rol", "sector")


@admin.register(CronogramaOficial)
class CronogramaOficialAdmin(admin.ModelAdmin):
    list_display = ("sector", "inicio_programado", "fin_programado", "fuente")
    list_filter = ("sector",)


@admin.register(ReporteCiudadano)
class ReporteCiudadanoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "sector", "tipo", "registrado_en")
    list_filter = ("tipo", "sector")


@admin.register(Prediccion)
class PrediccionAdmin(admin.ModelAdmin):
    list_display = ("sector", "cronograma", "riesgo", "probabilidad_desviacion", "desviacion_estimada_minutos")
    list_filter = ("riesgo", "sector")
