"""Aplicación didáctica: portal sencillo de pedidos, sin dependencias externas."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


def estado_por_tiempo(milisegundos):
    """Decide si el tiempo de respuesta es aceptable para este ejemplo."""
    if milisegundos < 0:
        raise ValueError("El tiempo no puede ser negativo")
    return "saludable" if milisegundos <= 500 else "revisar"


def estado_salud():
    """Obtiene el estado y el codigo HTTP de salud segun la configuracion."""
    # Cumple el modo de mantenimiento: solo el valor "true" desactiva la salud.
    mantenimiento = os.environ.get("MAINTENANCE_MODE", "false").strip().lower() == "true"
    return ("mantenimiento", 503) if mantenimiento else ("activo", 200)


def version_aplicacion():
    return os.environ.get("APP_VERSION", "1.0")


def obtener_limite_pedidos():
    version = version_aplicacion()
    limite_predeterminado = "20" if version == "2.0" else "10"
    limite = os.environ.get(
        "LIMITE_PEDIDOS",
        os.environ.get("LIMITE_PEDIDOS_DEFAULT", limite_predeterminado),
    )
    return int(limite)


class Manejador(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/pedidos/limite":
            respuesta = {
                "aplicacion": "portal-pedidos",
                "version": version_aplicacion(),
                "limite_pedidos": obtener_limite_pedidos(),
            }
            codigo = 200
        elif self.path in ("/", "/salud"):
            # La ruta de salud refleja mantenimiento; la pagina principal sigue activa.
            estado, codigo = estado_salud() if self.path == "/salud" else ("activo", 200)
            respuesta = {
                "aplicacion": "portal-pedidos",
                "estado": estado,
                "version": version_aplicacion(),
            }
        else:
            self.send_error(404, "Ruta no encontrada")
            return

        datos = json.dumps(respuesta).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", "8080"))
    print(f"Portal de ejemplo disponible en http://localhost:{puerto}")
    HTTPServer(("0.0.0.0", puerto), Manejador).serve_forever()
