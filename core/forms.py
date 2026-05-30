from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import PerfilUsuario, ReporteCiudadano, SectorElectrico


class RegistroUsuarioForm(UserCreationForm):
    first_name = forms.CharField(label="Nombres", max_length=150)
    last_name = forms.CharField(label="Apellidos", max_length=150)
    email = forms.EmailField(label="Correo electronico")
    sector = forms.ModelChoiceField(
        label="Sector electrico",
        queryset=SectorElectrico.objects.all(),
        required=False,
        help_text="Puedes dejarlo vacio y seleccionarlo despues.",
    )
    telefono = forms.CharField(label="Telefono", max_length=20, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email", "sector", "telefono"]


class PerfilUsuarioForm(forms.ModelForm):
    class Meta:
        model = PerfilUsuario
        fields = ["sector", "telefono"]


class ReporteCiudadanoForm(forms.ModelForm):
    class Meta:
        model = ReporteCiudadano
        fields = ["tipo", "observacion"]
        widgets = {
            "tipo": forms.RadioSelect,
            "observacion": forms.Textarea(attrs={"rows": 3, "placeholder": "Detalle opcional"}),
        }


class CargaCronogramaForm(forms.Form):
    archivo = forms.FileField(
        help_text="CSV con columnas: sector, provincia, canton, subestacion, inicio, fin"
    )
