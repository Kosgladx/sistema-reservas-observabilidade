import logging
import time

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import RecursoForm, ReservaForm
from .metrics import (
    RESERVAS_CANCELADAS_TOTAL,
    RESERVAS_CONCLUIDAS_TOTAL,
    RESERVAS_CONFLITANTES_TOTAL,
    RESERVAS_CRIADAS_TOTAL,
    RESERVAS_ERROS_APLICACAO_TOTAL,
    RESERVAS_OPERACAO_LENTA_SEGUNDOS,
)
from .models import Recurso, Reserva

logger = logging.getLogger("reservas")


def index(request):
    """Página principal: criação e listagem de reservas."""
    if request.method == "POST":
        form = ReservaForm(request.POST)
        if form.is_valid():
            reserva = form.save()
            RESERVAS_CRIADAS_TOTAL.inc()
            logger.info(
                "Reserva criada | id=%s recurso=%s responsavel=%s data=%s horario=%s-%s",
                reserva.id,
                reserva.recurso.nome,
                reserva.responsavel,
                reserva.data.isoformat(),
                reserva.hora_inicio.strftime("%H:%M"),
                reserva.hora_fim.strftime("%H:%M"),
            )
            messages.success(request, f"Reserva #{reserva.id} criada com sucesso.")
            return redirect("reservas:index")

        # Detecta se houve tentativa de reserva conflitante para log e métrica
        non_field_errors = form.non_field_errors().as_data()
        teve_conflito = any(getattr(err, "code", None) == "conflito_horario" for err in non_field_errors)
        if teve_conflito:
            RESERVAS_CONFLITANTES_TOTAL.inc()
            logger.warning(
                "Tentativa de reserva conflitante | recurso_id=%s responsavel=%s data=%s horario=%s-%s",
                request.POST.get("recurso"),
                request.POST.get("responsavel"),
                request.POST.get("data"),
                request.POST.get("hora_inicio"),
                request.POST.get("hora_fim"),
            )
    else:
        form = ReservaForm()

    status_filtro = request.GET.get("status", "").strip().upper()
    reservas = Reserva.objects.select_related("recurso").all()
    if status_filtro in {
        Reserva.STATUS_ATIVA,
        Reserva.STATUS_CANCELADA,
        Reserva.STATUS_CONCLUIDA,
    }:
        reservas = reservas.filter(status=status_filtro)

    context = {
        "form": form,
        "reservas": reservas,
        "recursos_ativos": Recurso.objects.filter(ativo=True).count(),
        "status_filtro": status_filtro,
    }
    return render(request, "reservas/index.html", context)


def gerenciar_recursos(request):
    """Cadastro e consulta de recursos disponíveis para reserva."""
    if request.method == "POST":
        form = RecursoForm(request.POST)
        if form.is_valid():
            recurso = form.save()
            logger.info(
                "Recurso cadastrado | id=%s nome=%s tipo=%s ativo=%s",
                recurso.id,
                recurso.nome,
                recurso.tipo,
                recurso.ativo,
            )
            messages.success(request, f"Recurso '{recurso.nome}' cadastrado com sucesso.")
            return redirect("reservas:recursos")
    else:
        form = RecursoForm()

    recursos = Recurso.objects.all()
    return render(request, "reservas/recursos.html", {"form": form, "recursos": recursos})


@require_POST
def cancelar_reserva(request, reserva_id):
    """Cancela uma reserva ativa."""
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    if reserva.status != Reserva.STATUS_ATIVA:
        messages.warning(request, "Apenas reservas ativas podem ser canceladas.")
        return redirect("reservas:index")

    reserva.status = Reserva.STATUS_CANCELADA
    reserva.save(update_fields=["status", "atualizado_em"])
    RESERVAS_CANCELADAS_TOTAL.inc()
    logger.info(
        "Reserva cancelada | id=%s recurso=%s responsavel=%s data=%s",
        reserva.id,
        reserva.recurso.nome,
        reserva.responsavel,
        reserva.data.isoformat(),
    )
    messages.info(request, f"Reserva #{reserva.id} cancelada.")
    return redirect("reservas:index")


@require_POST
def finalizar_reserva(request, reserva_id):
    """Finaliza/conclui uma reserva ativa."""
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    if reserva.status != Reserva.STATUS_ATIVA:
        messages.warning(request, "Apenas reservas ativas podem ser finalizadas.")
        return redirect("reservas:index")

    reserva.status = Reserva.STATUS_CONCLUIDA
    reserva.save(update_fields=["status", "atualizado_em"])
    RESERVAS_CONCLUIDAS_TOTAL.inc()
    logger.info(
        "Reserva concluída | id=%s recurso=%s responsavel=%s data=%s",
        reserva.id,
        reserva.recurso.nome,
        reserva.responsavel,
        reserva.data.isoformat(),
    )
    messages.success(request, f"Reserva #{reserva.id} finalizada com sucesso.")
    return redirect("reservas:index")


@require_GET
def simular_erro(request):
    """Cenário de erro obrigatório: registra log de erro, incrementa métrica e retorna HTTP 500."""
    RESERVAS_ERROS_APLICACAO_TOTAL.inc()
    try:
        raise RuntimeError("Erro simulado intencionalmente para demonstração de observabilidade.")
    except RuntimeError:
        logger.exception(
            "Erro intencional disparado na rota /erro/ | path=%s method=%s",
            request.path,
            request.method,
        )
        return render(
            request,
            "reservas/erro_500.html",
            {
                "mensagem": (
                    "Falha interna simulada com sucesso (HTTP 500). "
                    "O evento foi registrado nos logs e contabilizado nas métricas do Prometheus."
                )
            },
            status=500,
        )


@require_GET
def simular_lentidao(request):
    """Cenário de lentidão obrigatório: aguarda ~3 segundos para demonstrar latência."""
    try:
        segundos = float(request.GET.get("segundos", "3"))
    except ValueError:
        segundos = 3.0
    segundos = max(0.5, min(segundos, 10.0))

    inicio = time.monotonic()
    time.sleep(segundos)
    duracao = round(time.monotonic() - inicio, 3)

    RESERVAS_OPERACAO_LENTA_SEGUNDOS.observe(duracao)
    logger.warning(
        "Operação lenta concluída | path=%s duracao_segundos=%.3f",
        request.path,
        duracao,
    )
    return render(
        request,
        "reservas/lento.html",
        {"duracao": duracao},
    )


@require_GET
def healthcheck(request):
    """Endpoint leve de verificação de disponibilidade da aplicação."""
    return JsonResponse({"status": "ok"})
