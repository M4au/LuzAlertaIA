import csv
import io
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from .ai_engine import predecir_cronograma
from .models import CronogramaOficial, Prediccion, ReporteCiudadano, SectorElectrico


def importar_cronograma_csv(uploaded_file):
    decoded = uploaded_file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(decoded))
    required = {"sector", "provincia", "canton", "inicio", "fin"}
    missing = required - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"Faltan columnas obligatorias: {', '.join(sorted(missing))}")

    creados = 0
    with transaction.atomic():
        for row in reader:
            sector, _ = SectorElectrico.objects.get_or_create(
                nombre=row["sector"].strip(),
                defaults={
                    "provincia": row["provincia"].strip(),
                    "canton": row["canton"].strip(),
                    "subestacion": row.get("subestacion", "").strip(),
                },
            )
            CronogramaOficial.objects.create(
                sector=sector,
                inicio_programado=parse_datetime(row["inicio"]),
                fin_programado=parse_datetime(row["fin"]),
                fuente=uploaded_file.name,
            )
            creados += 1

    return creados


def parse_datetime(value):
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M"):
        try:
            parsed = datetime.strptime(value, fmt)
            return timezone.make_aware(parsed)
        except ValueError:
            continue
    raise ValueError(f"Fecha invalida: {value}")


def calcular_predicciones():
    total = 0
    for cronograma in CronogramaOficial.objects.select_related("sector").all():
        resultado = predecir_cronograma(cronograma)

        Prediccion.objects.update_or_create(
            sector=cronograma.sector,
            cronograma=cronograma,
            defaults={
                "probabilidad_desviacion": resultado.probabilidad,
                "desviacion_estimada_minutos": resultado.desviacion_minutos,
                "riesgo": resultado.riesgo,
                "recomendacion": resultado.recomendacion,
            },
        )
        total += 1
    return total
