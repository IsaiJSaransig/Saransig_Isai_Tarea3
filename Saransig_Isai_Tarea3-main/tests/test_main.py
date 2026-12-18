import json
import os
import threading
import unittest
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen
from unittest.mock import patch

from app.main import estado_por_tiempo


class PruebasRutaSalud(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Prueba la ruta HTTP real en un puerto efimero, sin iniciar el servidor de produccion.
        from app.main import Manejador

        cls.servidor = HTTPServer(("127.0.0.1", 0), Manejador)
        cls.hilo = threading.Thread(target=cls.servidor.serve_forever)
        cls.hilo.start()
        cls.url = "http://127.0.0.1:{}/salud".format(cls.servidor.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.hilo.join()
        cls.servidor.server_close()

    def consultar_salud(self, modo_mantenimiento=None):
        # Aisla cada caso del entorno que use quien ejecute las pruebas.
        with patch.dict(os.environ):
            if modo_mantenimiento is None:
                os.environ.pop("MAINTENANCE_MODE", None)
            else:
                os.environ["MAINTENANCE_MODE"] = modo_mantenimiento

            try:
                with urlopen(self.url) as respuesta:
                    return respuesta.status, json.loads(respuesta.read().decode("utf-8"))
            except HTTPError as respuesta:
                codigo = respuesta.code
                cuerpo = json.loads(respuesta.read().decode("utf-8"))
                respuesta.close()
                return codigo, cuerpo

    def test_salud_activa_si_mantenimiento_es_false(self):
        self.assertEqual(self.consultar_salud("false"), (
            200,
            {"aplicacion": "portal-pedidos", "estado": "activo", "version": "1.0"},
        ))

    def test_salud_activa_si_variable_no_esta_definida(self):
        self.assertEqual(self.consultar_salud(), (
            200,
            {"aplicacion": "portal-pedidos", "estado": "activo", "version": "1.0"},
        ))

    def test_salud_no_disponible_durante_mantenimiento(self):
        self.assertEqual(self.consultar_salud("true"), (
            503,
            {"aplicacion": "portal-pedidos", "estado": "mantenimiento", "version": "1.0"},
        ))


class PruebasEstado(unittest.TestCase):
    def test_respuesta_rapida(self):
        self.assertEqual(estado_por_tiempo(200), "saludable")

    def test_limite_aceptable(self):
        self.assertEqual(estado_por_tiempo(500), "saludable")

    def test_respuesta_lenta(self):
        self.assertEqual(estado_por_tiempo(750), "revisar")

    def test_rechaza_tiempo_negativo(self):
        with self.assertRaises(ValueError):
            estado_por_tiempo(-1)

    def test_supera_limite_aceptable(self):
        self.assertEqual(
            estado_por_tiempo(501),
            "revisar"
        )

if __name__ == "__main__":
    unittest.main()
