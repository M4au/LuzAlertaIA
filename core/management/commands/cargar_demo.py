from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import CronogramaOficial, PerfilUsuario, ReporteCiudadano, SectorElectrico
from core.services import calcular_predicciones


class Command(BaseCommand):
    help = "Carga datos de demostracion para LuzAlertaIA."

    def handle(self, *args, **options):
        User = get_user_model()
        admin, _ = User.objects.get_or_create(username="admin", defaults={"is_staff": True, "is_superuser": True})
        admin.set_password("admin12345")
        admin.is_staff = True
        admin.is_superuser = True
        admin.save()

        ciudadano, _ = User.objects.get_or_create(username="ciudadano")
        ciudadano.set_password("ciudadano123")
        ciudadano.save()

        sector, _ = SectorElectrico.objects.get_or_create(
            nombre="Milagro Centro",
            defaults={"provincia": "Guayas", "canton": "Milagro", "subestacion": "Milagro Norte"},
        )
        PerfilUsuario.objects.update_or_create(usuario=admin, defaults={"rol": PerfilUsuario.Rol.ADMINISTRADOR, "sector": sector})
        PerfilUsuario.objects.update_or_create(usuario=ciudadano, defaults={"rol": PerfilUsuario.Rol.CIUDADANO, "sector": sector})

        inicio = timezone.localtime(timezone.now()).replace(hour=18, minute=0, second=0, microsecond=0)
        CronogramaOficial.objects.filter(sector=sector, fuente="Demo").delete()
        cronograma = CronogramaOficial.objects.create(
            sector=sector,
            fuente="Demo",
            inicio_programado=inicio,
            fin_programado=inicio + timedelta(hours=2),
        )

        ReporteCiudadano.objects.filter(
            usuario=ciudadano,
            sector=sector,
            tipo=ReporteCiudadano.Tipo.CORTE,
        ).delete()
        ReporteCiudadano.objects.create(
            usuario=ciudadano,
            sector=sector,
            tipo=ReporteCiudadano.Tipo.CORTE,
            registrado_en=cronograma.inicio_programado - timedelta(minutes=18),
        )
        calcular_predicciones()
        self.stdout.write(self.style.SUCCESS("Demo lista. Usuarios: admin/admin12345 y ciudadano/ciudadano123"))
