# LuzAlertaIA

MVP inicial basado en el documento del proyecto de Construccion de Software.

## Modulos incluidos

- Autenticacion con Django.
- Registro publico de usuarios ciudadanos.
- Perfil de usuario vinculado a un sector electrico.
- Roles de ciudadano y administrador.
- Carga ETL de cronogramas oficiales por CSV.
- Reportes ciudadanos de corte y restablecimiento.
- Reportes rapidos desde el dashboard.
- Filtro de dashboard por fecha.
- Tabla de cronogramas oficiales visibles para seguimiento.
- Filtro anti-spam de reportes por usuario, sector y tipo durante 60 minutos.
- Motor predictivo estadistico inicial.
- Dashboard con semaforizacion de riesgo.

## Instalacion

```powershell
cd luzalertaia
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_demo
python manage.py runserver
```

Luego abre `http://127.0.0.1:8000`.

## Usuarios demo

- Administrador: `admin` / `admin12345`
- Ciudadano: `ciudadano` / `ciudadano123`

## Formato CSV para ETL

El archivo debe tener estas columnas:

```csv
sector,provincia,canton,subestacion,inicio,fin
Milagro Centro,Guayas,Milagro,Milagro Norte,2026-05-25 18:00,2026-05-25 20:00
```

Formatos de fecha aceptados:

- `YYYY-MM-DD HH:MM`
- `YYYY-MM-DDTHH:MM`
- `DD/MM/YYYY HH:MM`

## Siguientes mejoras recomendadas

- Cambiar SQLite por PostgreSQL para cumplir la arquitectura final.
- Agregar recuperacion de contrasena por correo.
- Implementar notificaciones push.
- Agregar API REST con JWT.
- Reemplazar el calculo estadistico por un modelo de series temporales cuando existan datos historicos suficientes.
