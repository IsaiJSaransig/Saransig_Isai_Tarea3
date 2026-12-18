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
            os.environ.pop("APP_VERSION", None)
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


class PruebasLimitePedidos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.main import Manejador

        cls.servidor = HTTPServer(("127.0.0.1", 0), Manejador)
        cls.hilo = threading.Thread(target=cls.servidor.serve_forever)
        cls.hilo.start()
        cls.url = "http://127.0.0.1:{}/pedidos/limite".format(cls.servidor.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.hilo.join()
        cls.servidor.server_close()

    def consultar_limite(self, version=None, limite=None, predeterminado=None):
        with patch.dict(os.environ):
            os.environ.pop("APP_VERSION", None)
            os.environ.pop("LIMITE_PEDIDOS", None)
            os.environ.pop("LIMITE_PEDIDOS_DEFAULT", None)
            if version is not None:
                os.environ["APP_VERSION"] = version
            if limite is not None:
                os.environ["LIMITE_PEDIDOS"] = str(limite)
            if predeterminado is not None:
                os.environ["LIMITE_PEDIDOS_DEFAULT"] = str(predeterminado)
            with urlopen(self.url) as respuesta:
                return respuesta.status, json.loads(respuesta.read().decode("utf-8"))

    def test_version_1_usa_limite_predeterminado_de_10(self):
        self.assertEqual(self.consultar_limite(), (
            200,
            {"aplicacion": "portal-pedidos", "version": "1.0", "limite_pedidos": 10},
        ))

    def test_version_2_usa_limite_predeterminado_de_20(self):
        self.assertEqual(self.consultar_limite(version="2.0"), (
            200,
            {"aplicacion": "portal-pedidos", "version": "2.0", "limite_pedidos": 20},
        ))

    def test_variable_de_entorno_sobrescribe_limite_predeterminado(self):
        self.assertEqual(self.consultar_limite(
            version="2.0",
            limite=5,
            predeterminado=20,
        ), (
            200,
            {"aplicacion": "portal-pedidos", "version": "2.0", "limite_pedidos": 5},
        ))


if __name__ == "__main__":
    unittest.main()
