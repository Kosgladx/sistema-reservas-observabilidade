from django import forms

from .models import Recurso, Reserva


class RecursoForm(forms.ModelForm):
    class Meta:
        model = Recurso
        fields = ["nome", "tipo", "descricao", "ativo"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Sala 01"}),
            "descricao": forms.TextInput(attrs={"placeholder": "Ex.: Capacidade para 20 pessoas"}),
        }


class ReservaForm(forms.ModelForm):
    class Meta:
        model = Reserva
        fields = ["recurso", "responsavel", "data", "hora_inicio", "hora_fim"]
        widgets = {
            "responsavel": forms.TextInput(attrs={"placeholder": "Ex.: João Silva"}),
            "data": forms.DateInput(attrs={"type": "date"}),
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "hora_fim": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["recurso"].queryset = Recurso.objects.filter(ativo=True)
