from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.db.models import Count
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms import CargaCronogramaForm, PerfilUsuarioForm, RegistroUsuarioForm, ReporteCiudadanoForm
from .models import CronogramaOficial, PerfilUsuario, Prediccion, ReporteCiudadano, SectorElectrico
from .services import calcular_predicciones, importar_cronograma_csv


def registro(request):
    if request.method == "POST":
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            PerfilUsuario.objects.create(
                usuario=usuario,
                sector=form.cleaned_data.get("sector"),
                telefono=form.cleaned_data.get("telefono", ""),
            )
            login(request, usuario)
            messages.success(request, "Cuenta creada correctamente.")
            return redirect("dashboard")
    else:
        form = RegistroUsuarioForm()

    return render(request, "registration/registro.html", {"form": form})


def obtener_perfil(usuario):
    perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
    return perfil


def es_administrador(usuario, perfil):
    return usuario.is_staff or perfil.rol == PerfilUsuario.Rol.ADMINISTRADOR


@login_required
def dashboard(request):
    perfil = obtener_perfil(request.user)
    if es_administrador(request.user, perfil):
        return dashboard_admin(request, perfil)
    return dashboard_ciudadano(request, perfil)


def dashboard_admin(request, perfil):
    fecha = request.GET.get("fecha", "")
    sector_id = request.GET.get("sector", "")
    predicciones = Prediccion.objects.select_related("sector", "cronograma")
    reportes = ReporteCiudadano.objects.select_related("sector", "usuario")
    cronogramas = CronogramaOficial.objects.select_related("sector")

    if sector_id:
        predicciones = predicciones.filter(sector_id=sector_id)
        reportes = reportes.filter(sector_id=sector_id)
        cronogramas = cronogramas.filter(sector_id=sector_id)

    if fecha:
        predicciones = predicciones.filter(cronograma__inicio_programado__date=fecha)
        cronogramas = cronogramas.filter(inicio_programado__date=fecha)

    resumen = predicciones.values("riesgo").annotate(total=Count("id"))
    return render(
        request,
        "dashboard_admin.html",
        {
            "perfil": perfil,
            "etl_form": CargaCronogramaForm(),
            "predicciones": predicciones[:12],
            "reportes": reportes[:10],
            "cronogramas": cronogramas[:10],
            "fecha": fecha,
            "sector_id": sector_id,
            "sectores": SectorElectrico.objects.all(),
            "resumen": {item["riesgo"]: item["total"] for item in resumen},
            "total_sectores": SectorElectrico.objects.count(),
            "total_usuarios": User.objects.count(),
            "total_cronogramas": CronogramaOficial.objects.count(),
            "total_reportes": ReporteCiudadano.objects.count(),
        },
    )


def dashboard_ciudadano(request, perfil):
    fecha = request.GET.get("fecha", "")
    predicciones = Prediccion.objects.select_related("sector", "cronograma")
    reportes = ReporteCiudadano.objects.select_related("sector", "usuario")
    cronogramas = CronogramaOficial.objects.select_related("sector")

    if perfil.sector:
        predicciones = predicciones.filter(sector=perfil.sector)
        reportes = reportes.filter(sector=perfil.sector)
        cronogramas = cronogramas.filter(sector=perfil.sector)
    else:
        predicciones = predicciones.none()
        reportes = reportes.none()
        cronogramas = cronogramas.none()

    if fecha:
        predicciones = predicciones.filter(cronograma__inicio_programado__date=fecha)
        cronogramas = cronogramas.filter(inicio_programado__date=fecha)

    resumen = predicciones.values("riesgo").annotate(total=Count("id"))
    proxima_prediccion = predicciones.first()
    proximo_cronograma = cronogramas.filter(inicio_programado__gte=timezone.now()).order_by("inicio_programado").first()
    return render(
        request,
        "dashboard_ciudadano.html",
        {
            "perfil": perfil,
            "predicciones": predicciones[:8],
            "proxima_prediccion": proxima_prediccion,
            "proximo_cronograma": proximo_cronograma,
            "reportes": reportes[:6],
            "cronogramas": cronogramas[:6],
            "fecha": fecha,
            "resumen": {item["riesgo"]: item["total"] for item in resumen},
        },
    )


@login_required
def perfil(request):
    perfil_usuario = obtener_perfil(request.user)
    if request.method == "POST":
        form = PerfilUsuarioForm(request.POST, instance=perfil_usuario)
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil actualizado correctamente.")
            return redirect("dashboard")
    else:
        form = PerfilUsuarioForm(instance=perfil_usuario)

    return render(request, "perfil.html", {"form": form})


@login_required
def crear_reporte(request):
    perfil_usuario = obtener_perfil(request.user)
    if not perfil_usuario.sector:
        messages.warning(request, "Primero vincula tu perfil a un sector electrico.")
        return redirect("perfil")

    if request.method == "POST":
        form = ReporteCiudadanoForm(request.POST)
        if form.is_valid():
            limite = timezone.now() - timedelta(minutes=60)
            duplicado = ReporteCiudadano.objects.filter(
                usuario=request.user,
                sector=perfil_usuario.sector,
                tipo=form.cleaned_data["tipo"],
                registrado_en__gte=limite,
            ).exists()
            if duplicado:
                messages.error(request, "Ya registraste un reporte similar durante la ultima hora.")
            else:
                reporte = form.save(commit=False)
                reporte.usuario = request.user
                reporte.sector = perfil_usuario.sector
                reporte.save()
                calcular_predicciones()
                messages.success(request, "Reporte ciudadano registrado.")
                return redirect("dashboard")
    else:
        form = ReporteCiudadanoForm()

    return render(request, "reporte_form.html", {"form": form})


@login_required
def reporte_rapido(request, tipo):
    perfil_usuario = obtener_perfil(request.user)
    if request.method != "POST":
        return redirect("dashboard")
    if not perfil_usuario.sector:
        messages.warning(request, "Primero vincula tu perfil a un sector electrico.")
        return redirect("perfil")
    if tipo not in ReporteCiudadano.Tipo.values:
        messages.error(request, "Tipo de reporte invalido.")
        return redirect("dashboard")

    limite = timezone.now() - timedelta(minutes=60)
    duplicado = ReporteCiudadano.objects.filter(
        usuario=request.user,
        sector=perfil_usuario.sector,
        tipo=tipo,
        registrado_en__gte=limite,
    ).exists()
    if duplicado:
        messages.error(request, "Ya registraste un reporte similar durante la ultima hora.")
        return redirect("dashboard")

    ReporteCiudadano.objects.create(usuario=request.user, sector=perfil_usuario.sector, tipo=tipo)
    calcular_predicciones()
    messages.success(request, "Reporte rapido registrado.")
    return redirect("dashboard")


@login_required
def recalcular_predicciones(request):
    perfil_usuario = obtener_perfil(request.user)
    if not es_administrador(request.user, perfil_usuario):
        messages.error(request, "Solo administradores pueden recalcular predicciones.")
        return redirect("dashboard")
    if request.method != "POST":
        return redirect("dashboard")

    total = calcular_predicciones()
    messages.success(request, f"Motor predictivo recalculado. Predicciones actualizadas: {total}.")
    return redirect("dashboard")


@login_required
def descargar_plantilla_csv(request):
    perfil_usuario = obtener_perfil(request.user)
    if not es_administrador(request.user, perfil_usuario):
        messages.error(request, "Solo administradores pueden descargar la plantilla ETL.")
        return redirect("dashboard")

    contenido = (
        "sector,provincia,canton,subestacion,inicio,fin\n"
        "Milagro Centro,Guayas,Milagro,Milagro Norte,2026-05-29 18:00,2026-05-29 20:00\n"
        "Milagro Sur,Guayas,Milagro,Milagro Sur,2026-05-29 20:00,2026-05-29 22:00\n"
        "Duran Centro,Guayas,Duran,Duran Principal,2026-05-30 08:00,2026-05-30 10:00\n"
    )
    response = HttpResponse(contenido, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="plantilla_cronograma_luzalertaia.csv"'
    return response


@login_required
def carga_etl(request):
    perfil_usuario = obtener_perfil(request.user)
    if perfil_usuario.rol != PerfilUsuario.Rol.ADMINISTRADOR and not request.user.is_staff:
        messages.error(request, "Solo administradores pueden acceder al modulo ETL.")
        return redirect("dashboard")

    if request.method == "POST":
        form = CargaCronogramaForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                creados = importar_cronograma_csv(form.cleaned_data["archivo"])
                calculadas = calcular_predicciones()
                messages.success(request, f"Se cargaron {creados} horarios y {calculadas} predicciones.")
                return redirect("dashboard")
            except ValueError as exc:
                messages.error(request, str(exc))
    else:
        form = CargaCronogramaForm()

    cronogramas = CronogramaOficial.objects.select_related("sector")[:10]
    return render(request, "etl_form.html", {"form": form, "cronogramas": cronogramas})
