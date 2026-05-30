from django.core.management.base import BaseCommand

from core.services import calcular_predicciones


class Command(BaseCommand):
    help = "Calcula predicciones a partir de cronogramas oficiales y reportes ciudadanos."

    def handle(self, *args, **options):
        total = calcular_predicciones()
        self.stdout.write(self.style.SUCCESS(f"Predicciones calculadas: {total}"))
