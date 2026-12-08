from datetime import date, time

from django.test import TestCase
from django.urls import reverse

from .metrics import (
    RESERVAS_CANCELADAS_TOTAL,
    RESERVAS_CONCLUIDAS_TOTAL,
    RESERVAS_CONFLITANTES_TOTAL,
    RESERVAS_CRIADAS_TOTAL,
    RESERVAS_ERROS_APLICACAO_TOTAL,
)
from .models import Recurso, Reserva


class ReservasObservabilidadeTests(TestCase):
    def setUp(self):
        self.recurso = Recurso.objects.create(nome="Sala 01", tipo="SALA", ativo=True)

    def test_criar_reserva_valida_incrementa_metrica(self):
        antes = RESERVAS_CRIADAS_TOTAL._value.get()
        resp = self.client.post(
            reverse("reservas:index"),
            {
                "recurso": self.recurso.id,
                "responsavel": "João Silva",
                "data": "2026-11-25",
                "hora_inicio": "14:00",
                "hora_fim": "15:00",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Reserva.objects.count(), 1)
        self.assertEqual(RESERVAS_CRIADAS_TOTAL._value.get(), antes + 1)

    def test_impedir_reserva_conflitante_e_incrementar_metrica(self):
        Reserva.objects.create(
            recurso=self.recurso,
            responsavel="João Silva",
            data=date(2026, 11, 25),
            hora_inicio=time(14, 0),
            hora_fim=time(15, 0),
        )
        antes = RESERVAS_CONFLITANTES_TOTAL._value.get()
        resp = self.client.post(
            reverse("reservas:index"),
            {
                "recurso": self.recurso.id,
                "responsavel": "Maria Souza",
                "data": "2026-11-25",
                "hora_inicio": "14:30",
                "hora_fim": "15:30",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Reserva.objects.count(), 1)
        self.assertEqual(RESERVAS_CONFLITANTES_TOTAL._value.get(), antes + 1)

    def test_cancelar_e_finalizar_reservas(self):
        r1 = Reserva.objects.create(
            recurso=self.recurso,
            responsavel="Ana",
            data=date(2026, 11, 26),
            hora_inicio=time(9, 0),
            hora_fim=time(10, 0),
        )
        r2 = Reserva.objects.create(
            recurso=self.recurso,
            responsavel="Carlos",
            data=date(2026, 11, 26),
            hora_inicio=time(10, 0),
            hora_fim=time(11, 0),
        )
        canceladas_antes = RESERVAS_CANCELADAS_TOTAL._value.get()
        concluidas_antes = RESERVAS_CONCLUIDAS_TOTAL._value.get()

        self.client.post(reverse("reservas:cancelar", args=[r1.id]))
        self.client.post(reverse("reservas:finalizar", args=[r2.id]))

        r1.refresh_from_db()
        r2.refresh_from_db()
        self.assertEqual(r1.status, Reserva.STATUS_CANCELADA)
        self.assertEqual(r2.status, Reserva.STATUS_CONCLUIDA)
        self.assertEqual(RESERVAS_CANCELADAS_TOTAL._value.get(), canceladas_antes + 1)
        self.assertEqual(RESERVAS_CONCLUIDAS_TOTAL._value.get(), concluidas_antes + 1)

    def test_rota_erro_retorna_500_e_incrementa_metrica(self):
        antes = RESERVAS_ERROS_APLICACAO_TOTAL._value.get()
        resp = self.client.get(reverse("reservas:simular_erro"))
        self.assertEqual(resp.status_code, 500)
        self.assertEqual(RESERVAS_ERROS_APLICACAO_TOTAL._value.get(), antes + 1)

    def test_rota_lenta_responde_200(self):
        resp = self.client.get(reverse("reservas:simular_lentidao") + "?segundos=0.5")
        self.assertEqual(resp.status_code, 200)

    def test_endpoint_metrics_expoe_metricas_customizadas(self):
        resp = self.client.get("/metrics")
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode("utf-8")
        self.assertIn("reservas_criadas_total", body)
        self.assertIn("reservas_canceladas_total", body)
        self.assertIn("reservas_conflitantes_total", body)
        self.assertIn("reservas_concluidas_total", body)
        self.assertIn("reservas_erros_aplicacao_total", body)

    def test_healthcheck(self):
        resp = self.client.get(reverse("reservas:health"))
        self.assertEqual(resp.status_code, 200)
        self.assertJSONEqual(resp.content, {"status": "ok"})
