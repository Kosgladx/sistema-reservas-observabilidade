from django.urls import path

from . import views

app_name = "reservas"

urlpatterns = [
    path("", views.index, name="index"),
    path("recursos/", views.gerenciar_recursos, name="recursos"),
    path("reservas/<int:reserva_id>/cancelar/", views.cancelar_reserva, name="cancelar"),
    path("reservas/<int:reserva_id>/finalizar/", views.finalizar_reserva, name="finalizar"),
    path("erro/", views.simular_erro, name="simular_erro"),
    path("lento/", views.simular_lentidao, name="simular_lentidao"),
    path("health/", views.healthcheck, name="health"),
]
