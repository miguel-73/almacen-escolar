from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.permisos import tiene
from apps.usuarios.roles import Capacidad

from . import selectors, services
from .actas import acta_entrega, certificado_paz_y_salvo, pendientes_de
from .serializers import (
    AsignacionCrearSerializer,
    AsignacionSerializer,
    FiltroAsignacionesSerializer,
    RecepcionSerializer,
)

VER = Capacidad.ASIGNACIONES_VER
OPERAR = Capacidad.ASIGNACIONES_EDITAR


def _pdf(contenido: bytes, nombre: str) -> HttpResponse:
    return HttpResponse(
        contenido,
        content_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nombre}.pdf"'},
    )


class AsignacionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = AsignacionSerializer
    capacidades = {
        "list": VER,
        "retrieve": VER,
        "acta": VER,
        "resumen": VER,
        "create": OPERAR,
        "recibir": OPERAR,
    }

    def get_queryset(self):
        # Quien no opera el almacén (un docente) solo ve lo que tiene a su cargo.
        propias = None if tiene(self.request, OPERAR) else self.request.user.id
        if self.action != "list":
            return selectors.asignaciones_listar(persona_id=propias)
        filtros = FiltroAsignacionesSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        d = filtros.validated_data
        return selectors.asignaciones_listar(
            estado=d["estado"], persona_id=propias or d.get("persona")
        )

    def _responder(self, pk: int, codigo: int = status.HTTP_200_OK) -> Response:
        return Response(
            AsignacionSerializer(selectors.asignaciones_listar().get(pk=pk)).data, status=codigo
        )

    def create(self, request: Request) -> Response:
        entrada = AsignacionCrearSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        asignacion = services.asignar(usuario=request.user, **entrada.validated_data)
        return self._responder(asignacion.pk, status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def resumen(self, request: Request) -> Response:
        return Response(selectors.resumen_asignaciones())

    @action(detail=True, methods=["get"])
    def acta(self, request: Request, pk: str) -> HttpResponse:
        asignacion = self.get_object()
        return _pdf(acta_entrega(asignacion), asignacion.numero)

    @action(detail=True, methods=["post"])
    def recibir(self, request: Request, pk: str) -> Response:
        entrada = RecepcionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        services.recibir(
            asignacion=self.get_object(),
            recibido_por=request.user,
            recibidos=[services.Recibido(**r) for r in entrada.validated_data["items"]],
        )
        return self._responder(int(pk))


class PazYSalvoView(APIView):
    """GET da los pendientes de la persona; con ?formato=pdf, el certificado para imprimir.
    Cada persona puede pedir el suyo; el de otros, quien opera el almacén."""

    capacidades = {"GET": VER}

    def get(self, request: Request, persona_id: int) -> Response | HttpResponse:
        if persona_id != request.user.id and not tiene(request, OPERAR):
            return Response({"detail": "Solo puede consultar su propio paz y salvo."}, status=403)
        persona = get_object_or_404(get_user_model(), pk=persona_id)
        if request.query_params.get("formato") == "pdf":
            return _pdf(
                certificado_paz_y_salvo(persona, request.user), f"paz-y-salvo-{persona.username}"
            )
        pendientes = pendientes_de(persona)
        return Response(
            {
                "paz_y_salvo": not pendientes,
                "pendientes": [
                    {"codigo": c, "nombre": n, "situacion": s, "documento": d}
                    for c, n, s, d in pendientes
                ],
            }
        )
