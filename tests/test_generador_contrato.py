"""Pruebas de contrato del generador P4: no consultan servicios externos."""
import unittest

from src.synthetic import generador_planta as p4


class TestContratoGenerador(unittest.TestCase):
    def test_retrabajo_identificable_por_modelo_y_anio(self):
        parque = p4.gen_parque()
        retrabajo = p4.gen_retrabajo()
        self.assertIn("model_year", retrabajo.columns)
        self.assertEqual(4575, len(retrabajo))
        self.assertFalse(retrabajo.isna().any().any())
        self.assertFalse(
            retrabajo.duplicated(
                subset=["fecha_sk", "planta", "model", "model_year"]
            ).any()
        )
        claves = set(map(tuple, parque[["model", "model_year"]].itertuples(index=False, name=None)))
        referenciadas = set(
            map(tuple, retrabajo[["model", "model_year"]].itertuples(index=False, name=None))
        )
        self.assertFalse(referenciadas - claves)

    def test_parametros_costos(self):
        parametros = p4.gen_parametros()
        self.assertEqual(
            {"costo_hora_planta", "costo_recall_unidad"},
            set(parametros["clave"]),
        )


if __name__ == "__main__":
    unittest.main()
