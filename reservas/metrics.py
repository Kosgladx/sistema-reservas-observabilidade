import time

from prometheus_client import Counter, Histogram

# Métricas customizadas de negócio exigidas para monitoramento no Prometheus/Grafana
RESERVAS_CRIADAS_TOTAL = Counter(
    "reservas_criadas_total",
    "Total de reservas criadas com sucesso",
)

RESERVAS_CANCELADAS_TOTAL = Counter(
    "reservas_canceladas_total",
    "Total de reservas canceladas",
)

RESERVAS_CONFLITANTES_TOTAL = Counter(
    "reservas_conflitantes_total",
    "Total de tentativas de reserva bloqueadas por conflito de horário",
)

RESERVAS_CONCLUIDAS_TOTAL = Counter(
    "reservas_concluidas_total",
    "Total de reservas finalizadas/concluídas",
)

RESERVAS_ERROS_APLICACAO_TOTAL = Counter(
    "reservas_erros_aplicacao_total",
    "Total de erros intencionais ou inesperados registrados na aplicação",
)

RESERVAS_OPERACAO_LENTA_SEGUNDOS = Histogram(
    "reservas_operacao_lenta_segundos",
    "Duração em segundos das chamadas à rota de lentidão simulada",
    buckets=(0.5, 1.0, 2.0, 3.0, 5.0, 10.0),
)

# Histograma sem labels dinâmicos (já nasce zerado no startup), garantindo captura desde a 1ª requisição
RESERVAS_LATENCIA_REQUISICAO_SEGUNDOS = Histogram(
    "reservas_latencia_requisicao_segundos",
    "Tempo de resposta em segundos das requisições da aplicação (excluindo /metrics)",
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0),
)


class LatenciaAppMiddleware:
    """Registra a latência de todas as requisições da aplicação (exceto /metrics)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/metrics") or request.path.startswith("/static/"):
            return self.get_response(request)
        inicio = time.monotonic()
        try:
            return self.get_response(request)
        finally:
            RESERVAS_LATENCIA_REQUISICAO_SEGUNDOS.observe(time.monotonic() - inicio)
