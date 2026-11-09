from django.http import HttpResponse
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Institucion
from apps.usuarios.permisos import tiene
from apps.usuarios.roles import Capacidad

from .catalogo import REPORTES, Filtro, Reporte, Resultado, generar
from .exportar import a_excel, a_pdf, nombre_archivo
from .graficas import graficas_de
from .tablero import datos_tablero

TIPOS_ARCHIVO = {
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", a_excel),
    "pdf": ("application/pdf", a_pdf),
}


def _filtro(filtro: Filtro) -> dict:
    opciones = filtro.opciones() if filtro.opciones else []
    return {
        "clave": filtro.clave,
        "titulo": filtro.titulo,
        "tipo": filtro.tipo,
        "opciones": [{"valor": v, "nombre": n} for v, n in opciones],
    }


def _definicion(reporte: Reporte) -> dict:
    return {
        "clave": reporte.clave,
        "titulo": reporte.titulo,
        "descripcion": reporte.descripcion,
        "ejemplo": reporte.ejemplo,
        "nota": reporte.nota,
        "agrupar_por": reporte.agrupar_por,
        "columnas": [
            {"clave": c.clave, "titulo": c.titulo, "tipo": c.tipo, "sumar": c.sumar}
            for c in reporte.columnas
        ],
    }


def _datos(resultado: Resultado) -> dict:
    return {
        "filas": resultado.filas,
        "totales": resultado.totales,
        "filtros_aplicados": [{"titulo": t, "valor": v} for t, v in resultado.filtros_aplicados],
        "generado": resultado.generado,
        "graficas": graficas_de(resultado),
    }


class CatalogoReportesView(APIView):
    """Los reportes disponibles, sin filtros ni datos (para la pantalla de inicio)."""

    capacidades = {"GET": Capacidad.REPORTES_VER}

    def get(self, request: Request) -> Response:
        return Response([_definicion(r) for r in REPORTES.values()])


class ReporteView(APIView):
    """Un reporte con sus filtros y datos. `?formato=xlsx` o `?formato=pdf` lo descarga."""

    capacidades = {"GET": Capacidad.REPORTES_VER}

    def get(self, request: Request, clave: str) -> Response | HttpResponse:
        reporte = REPORTES.get(clave)
        if reporte is None:
            raise NotFound("Ese reporte no existe.")
        # ponytail: sin paginar; un colegio tiene pocos miles de bienes. Paginar si crece.
        resultado = generar(reporte, request.query_params)
        formato = request.query_params.get("formato", "")
        if formato in TIPOS_ARCHIVO:
            tipo, exportar = TIPOS_ARCHIVO[formato]
            return HttpResponse(
                exportar(resultado),
                content_type=tipo,
                headers={
                    "Content-Disposition": (
                        f'attachment; filename="{nombre_archivo(resultado, formato)}"'
                    )
                },
            )
        return Response(
            {
                **_definicion(reporte),
                "institucion": Institucion.actual().nombre,
                "filtros": [_filtro(f) for f in reporte.filtros],
                **_datos(resultado),
            }
        )


class TableroView(APIView):
    """Cifras, alertas, gráficas y actividad del tablero de inicio. Lo ven todos los roles."""

    capacidades = {"GET": Capacidad.INVENTARIO_VER}

    def get(self, request: Request) -> Response:
        # Quien no ve los préstamos de todos solo recibe alertas de los suyos.
        propios = None if tiene(request, Capacidad.PRESTAMOS_VER_TODOS) else request.user.id
        return Response(datos_tablero(solicitante_id=propios))
