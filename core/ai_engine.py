from dataclasses import dataclass
from statistics import mean, pstdev

from django.utils import timezone

from .models import CronogramaOficial, Prediccion, ReporteCiudadano


@dataclass
class ResultadoIA:
    probabilidad: int
    desviacion_minutos: int
    riesgo: str
    recomendacion: str


def predecir_cronograma(cronograma):
    muestras = construir_muestras_sector(cronograma)
    muestras_directas = muestras_cercanas_al_cronograma(cronograma)

    if muestras_directas:
        muestras_usadas = limpiar_outliers(muestras_directas)
        origen = "reportes del dia"
    else:
        muestras_usadas = limpiar_outliers(muestras)
        origen = "historial del sector"

    if not muestras_usadas:
        return ResultadoIA(
            probabilidad=8,
            desviacion_minutos=0,
            riesgo=Prediccion.Riesgo.VERDE,
            recomendacion="IA sin muestra suficiente: use el horario oficial y continue monitoreando reportes.",
        )

    desviacion = calcular_desviacion_ponderada(muestras_usadas)
    dispersion = pstdev(muestras_usadas) if len(muestras_usadas) > 1 else 0
    confianza = calcular_confianza(len(muestras_usadas), dispersion)
    probabilidad = calcular_probabilidad(desviacion, confianza, dispersion)
    riesgo = clasificar_riesgo_ia(probabilidad, desviacion)
    recomendacion = crear_recomendacion_ia(riesgo, desviacion, probabilidad, len(muestras_usadas), origen)

    return ResultadoIA(
        probabilidad=probabilidad,
        desviacion_minutos=desviacion,
        riesgo=riesgo,
        recomendacion=recomendacion,
    )


def construir_muestras_sector(cronograma):
    muestras = []
    cronogramas = CronogramaOficial.objects.filter(sector=cronograma.sector).order_by("inicio_programado")
    for oficial in cronogramas:
        muestras.extend(muestras_cercanas_al_cronograma(oficial))
    return muestras


def muestras_cercanas_al_cronograma(cronograma):
    inicio = cronograma.inicio_programado
    ventana_inicio = inicio - timezone.timedelta(hours=4)
    ventana_fin = inicio + timezone.timedelta(hours=4)
    reportes = ReporteCiudadano.objects.filter(
        sector=cronograma.sector,
        tipo=ReporteCiudadano.Tipo.CORTE,
        registrado_en__gte=ventana_inicio,
        registrado_en__lte=ventana_fin,
    )
    return [
        int((reporte.registrado_en - inicio).total_seconds() / 60)
        for reporte in reportes
    ]


def limpiar_outliers(muestras):
    if len(muestras) < 4:
        return muestras

    ordenadas = sorted(muestras)
    q1 = percentil(ordenadas, 25)
    q3 = percentil(ordenadas, 75)
    rango = q3 - q1
    limite_inferior = q1 - 1.5 * rango
    limite_superior = q3 + 1.5 * rango
    filtradas = [valor for valor in muestras if limite_inferior <= valor <= limite_superior]
    return filtradas or muestras


def percentil(valores, porcentaje):
    posicion = (len(valores) - 1) * porcentaje / 100
    inferior = int(posicion)
    superior = min(inferior + 1, len(valores) - 1)
    fraccion = posicion - inferior
    return valores[inferior] + (valores[superior] - valores[inferior]) * fraccion


def calcular_desviacion_ponderada(muestras):
    if len(muestras) == 1:
        return muestras[0]

    pesos = list(range(1, len(muestras) + 1))
    total_pesos = sum(pesos)
    return round(sum(valor * peso for valor, peso in zip(muestras, pesos)) / total_pesos)


def calcular_confianza(cantidad_muestras, dispersion):
    base = min(80, cantidad_muestras * 18)
    penalizacion = min(45, round(dispersion * 1.4))
    return max(10, base - penalizacion)


def calcular_probabilidad(desviacion, confianza, dispersion):
    impacto_desviacion = min(55, abs(desviacion) * 3)
    impacto_confianza = round(confianza * 0.35)
    impacto_dispersion = min(18, round(dispersion * 0.6))
    return min(95, max(5, impacto_desviacion + impacto_confianza + impacto_dispersion))


def clasificar_riesgo_ia(probabilidad, desviacion):
    if probabilidad >= 65 or desviacion <= -15:
        return Prediccion.Riesgo.ROJO
    if probabilidad >= 35 or abs(desviacion) >= 10:
        return Prediccion.Riesgo.AMARILLO
    return Prediccion.Riesgo.VERDE


def crear_recomendacion_ia(riesgo, desviacion, probabilidad, muestras, origen):
    direccion = "adelanto" if desviacion < 0 else "retraso"
    minutos = abs(desviacion)
    base = f"IA estadistica v1: {muestras} muestras de {origen}, {probabilidad}% de desviacion."
    if riesgo == Prediccion.Riesgo.ROJO:
        return f"{base} Alto riesgo de {direccion} de {minutos} min; active respaldo electrico y guarde informacion."
    if riesgo == Prediccion.Riesgo.AMARILLO:
        return f"{base} Posible {direccion} de {minutos} min; prepare equipos y conectividad alternativa."
    return f"{base} Riesgo bajo; el horario oficial parece estable para este sector."
