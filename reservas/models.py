from django.core.exceptions import ValidationError
from django.db import models


class Recurso(models.Model):
    TIPO_CHOICES = [
        ("SALA", "Sala"),
        ("LABORATORIO", "Laboratório"),
        ("EQUIPAMENTO", "Equipamento"),
        ("OUTRO", "Outro"),
    ]

    nome = models.CharField("Nome do recurso", max_length=120, unique=True)
    tipo = models.CharField("Tipo", max_length=20, choices=TIPO_CHOICES, default="SALA")
    descricao = models.CharField("Descrição", max_length=255, blank=True)
    ativo = models.BooleanField("Disponível para reserva", default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Recurso"
        verbose_name_plural = "Recursos"

    def __str__(self) -> str:
        return f"{self.nome} ({self.get_tipo_display()})"


class Reserva(models.Model):
    STATUS_ATIVA = "ATIVA"
    STATUS_CANCELADA = "CANCELADA"
    STATUS_CONCLUIDA = "CONCLUIDA"

    STATUS_CHOICES = [
        (STATUS_ATIVA, "Ativa"),
        (STATUS_CANCELADA, "Cancelada"),
        (STATUS_CONCLUIDA, "Concluída"),
    ]

    recurso = models.ForeignKey(
        Recurso,
        on_delete=models.PROTECT,
        related_name="reservas",
        verbose_name="Recurso",
    )
    responsavel = models.CharField("Responsável", max_length=120)
    data = models.DateField("Data da reserva")
    hora_inicio = models.TimeField("Horário de início")
    hora_fim = models.TimeField("Horário de término")
    status = models.CharField(
        "Status",
        max_length=15,
        choices=STATUS_CHOICES,
        default=STATUS_ATIVA,
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-data", "-hora_inicio"]
        verbose_name = "Reserva"
        verbose_name_plural = "Reservas"

    def __str__(self) -> str:
        return (
            f"{self.recurso.nome} - {self.responsavel} "
            f"({self.data:%d/%m/%Y} {self.hora_inicio:%H:%M}-{self.hora_fim:%H:%M})"
        )

    def existe_conflito(self) -> bool:
        """Verifica se há outra reserva ATIVA para o mesmo recurso, data e faixa de horário."""
        if not (self.recurso_id and self.data and self.hora_inicio and self.hora_fim):
            return False

        qs = Reserva.objects.filter(
            recurso_id=self.recurso_id,
            data=self.data,
            status=self.STATUS_ATIVA,
            hora_inicio__lt=self.hora_fim,
            hora_fim__gt=self.hora_inicio,
        )
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        return qs.exists()

    def clean(self) -> None:
        errors = {}

        if self.recurso_id and not self.recurso.ativo:
            errors["recurso"] = "O recurso selecionado não está disponível para reserva."

        if self.hora_inicio and self.hora_fim and self.hora_fim <= self.hora_inicio:
            errors["hora_fim"] = "O horário de término deve ser posterior ao horário de início."

        if not errors and self.status == self.STATUS_ATIVA and self.existe_conflito():
            raise ValidationError(
                "Já existe uma reserva ativa para este recurso nesse intervalo de data e horário.",
                code="conflito_horario",
            )

        if errors:
            raise ValidationError(errors)
