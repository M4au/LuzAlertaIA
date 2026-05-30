from django.conf import settings
from django.db import models
from django.utils import timezone


class SectorElectrico(models.Model):
    nombre = models.CharField(max_length=120, unique=True)
    provincia = models.CharField(max_length=80)
    canton = models.CharField(max_length=80)
    subestacion = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["provincia", "canton", "nombre"]

    def __str__(self):
        return f"{self.nombre} - {self.canton}"


class PerfilUsuario(models.Model):
    class Rol(models.TextChoices):
        CIUDADANO = "ciudadano", "Ciudadano"
        ADMINISTRADOR = "administrador", "Administrador"

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.CIUDADANO)
    sector = models.ForeignKey(SectorElectrico, on_delete=models.SET_NULL, null=True, blank=True)
    telefono = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.usuario.get_username()


class CronogramaOficial(models.Model):
    sector = models.ForeignKey(SectorElectrico, on_delete=models.CASCADE)
    inicio_programado = models.DateTimeField()
    fin_programado = models.DateTimeField()
    fuente = models.CharField(max_length=120, default="Carga ETL")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-inicio_programado"]

    def __str__(self):
        return f"{self.sector} {self.inicio_programado:%Y-%m-%d %H:%M}"


class ReporteCiudadano(models.Model):
    class Tipo(models.TextChoices):
        CORTE = "corte", "Corte"
        RESTABLECIMIENTO = "restablecimiento", "Restablecimiento"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    sector = models.ForeignKey(SectorElectrico, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    registrado_en = models.DateTimeField(default=timezone.now)
    observacion = models.TextField(blank=True)

    class Meta:
        ordering = ["-registrado_en"]

    def __str__(self):
        return f"{self.tipo} {self.sector} {self.registrado_en:%Y-%m-%d %H:%M}"


class Prediccion(models.Model):
    class Riesgo(models.TextChoices):
        VERDE = "verde", "Verde"
        AMARILLO = "amarillo", "Amarillo"
        ROJO = "rojo", "Rojo"

    sector = models.ForeignKey(SectorElectrico, on_delete=models.CASCADE)
    cronograma = models.ForeignKey(CronogramaOficial, on_delete=models.CASCADE)
    probabilidad_desviacion = models.PositiveSmallIntegerField(default=0)
    desviacion_estimada_minutos = models.IntegerField(default=0)
    riesgo = models.CharField(max_length=10, choices=Riesgo.choices, default=Riesgo.VERDE)
    recomendacion = models.CharField(max_length=255, blank=True)
    calculada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cronograma__inicio_programado"]
        unique_together = ["sector", "cronograma"]

    def __str__(self):
        return f"{self.sector} {self.riesgo} {self.probabilidad_desviacion}%"
