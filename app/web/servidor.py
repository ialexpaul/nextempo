"""NexTempo en tu propia computadora, sin librerias de pantalla.

Ejecutar desde la raiz del repo:   python app/web/servidor.py        (o doble clic en NexTempo.bat)
Solo atiende a este equipo (127.0.0.1). Al arrancar deja calculados los casos de la demostracion.
"""
from __future__ import annotations

import json
import pathlib
import sys
import threading
import webbrowser
from datetime import date
from decimal import localcontext
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
sys.path.insert(0, str(AQUI))

import vista
from nextempo import casos_demo as cd

PUERTO = 8600
COMPLETOS = set()               # solicitudes que ya tienen sus alternativas calculadas


@lru_cache(maxsize=128)
def _calcular(cid: str, monto: int, cuotas: int, desembolso: date, factor: str, completo: bool) -> dict:
    with localcontext() as contexto:
        contexto.prec = 40      # la precision del motor financiero, tambien en este hilo
        r = cd.correr(cid, monto=monto, cuotas=cuotas, desembolso=desembolso, factor=factor, con_palancas=completo)
    r["cid"] = cid
    r["pendiente"] = not completo and r["recomendacion"][0] in ("no_viable", "determinista")
    return r


def calcular(*clave, rapido: bool = False) -> dict:
    """Con rapido=True responde sin buscar alternativas, salvo que ya esten calculadas."""
    completo = not rapido or clave in COMPLETOS
    r = _calcular(*clave, completo)
    if completo:
        COMPLETOS.add(clave)
    return r


def clave_de(cid: str):
    c = cd.CASOS[cid]
    return cid, int(c.monto), c.cuotas, c.desembolso, f"{float(c.factor):.2f}"


def leer(parametros: dict):
    """Valida lo que llega del navegador. Lanza ValueError si no sirve."""
    def uno(nombre):
        return parametros.get(nombre, [""])[0]

    cid = uno("cid")
    if cid not in cd.CASOS:
        raise ValueError("caso desconocido")
    monto, cuotas, factor = int(float(uno("monto"))), int(uno("cuotas")), float(uno("factor"))
    if not (250 <= monto <= 20000 and 3 <= cuotas <= 14 and 0.30 <= factor <= 0.65):
        raise ValueError("fuera de rango: monto 250 a 20000, cuotas 3 a 14, factor 0.30 a 0.65")
    return cid, monto, cuotas, date.fromisoformat(uno("fecha")), f"{factor:.2f}"


def casos_json() -> str:
    return json.dumps({k: {"monto": int(c.monto), "cuotas": c.cuotas, "fecha": c.desembolso.isoformat(),
                           "factor": f"{float(c.factor):.2f}"} for k, c in cd.CASOS.items()})


class Manejador(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (nombre que exige http.server)
        url = urlparse(self.path)
        try:
            if url.path == "/":
                self.responder(200, vista.pagina(casos_json()))
            elif url.path == "/panel":
                q = parse_qs(url.query)
                r = calcular(*leer(q), rapido=q.get("rapido") == ["1"])
                self.responder(200, vista.panel(r, q.get("comparar", [""])[0]))
            else:
                self.responder(404, "No existe")
        except ValueError as error:
            self.responder(400, vista.e(f"Dato no valido: {error}"))
        except (ConnectionError, BrokenPipeError):
            pass                # el navegador cancelo el pedido
        except Exception as error:  # se muestra el motivo y el programa sigue atendiendo
            print("error:", repr(error))
            self.responder(500, "Error al calcular. Revisa la ventana de NexTempo.")

    def responder(self, estado: int, cuerpo: str) -> None:
        datos = cuerpo.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, *args):
        pass


def preparar() -> None:
    """Calcula de antemano los casos y la primera alternativa de cada uno."""
    for cid in cd.CASOS:
        r = calcular(*clave_de(cid))
        if r["palancas"]:
            o = r["palancas"][0]
            _, monto, _, _, factor = clave_de(cid)
            calcular(cid, monto, o["cuotas"], o["desembolso"], factor)
        print(f"  {cid} listo")
    print("Todos los casos estan calculados. Ya puedes exponer.")


def main(puerto: int = PUERTO, abrir: bool = True) -> None:
    ThreadingHTTPServer.allow_reuse_address = False
    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
    except OSError:
        print(f"El puerto {puerto} esta ocupado. NexTempo ya podria estar abierto en http://localhost:{puerto}")
        return
    direccion = f"http://localhost:{puerto}"
    print(f"NexTempo abierto en {direccion}   (para cerrar: Ctrl+C)")
    threading.Thread(target=preparar, daemon=True).start()
    if abrir:
        webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Cerrado.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else PUERTO, "--sin-navegador" not in sys.argv)
