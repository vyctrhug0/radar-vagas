"""Dados fictícios; nenhuma consulta sai para a internet."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fontes_alagoas as fontes  # noqa: E402


def gupy(id_, nome, empresa="Empresa X", **extra):
    return {"id": id_, "name": nome, "careerPageName": empresa, "city": "Maceió",
            "state": "Alagoas", "description": "<p>Texto&nbsp;da vaga</p>", **extra}


class Fontes(unittest.TestCase):
    def test_filtro_de_cargos(self):
        self.assertTrue(fontes.relevante("Eletricista de Redes", "Qualquer"))
        self.assertTrue(fontes.relevante("Assistente Técnico", "Águas do Sertão"))
        self.assertFalse(fontes.relevante("Assistente Técnico", "Loja"))
        self.assertFalse(fontes.relevante("Jovem Aprendiz - Manutenção", "Grupo Equatorial"))
        self.assertFalse(fontes.relevante("Camareira", "Hotel Ponta Verde"))

    def test_gupy_pagina_ate_o_fim_e_descarta_encerrada(self):
        pedidos = []

        def obter(url, params):
            pedidos.append(params)
            if "state" not in params:
                return {"data": []}
            if params["offset"] == 0:
                return {"data": [gupy(i, "Vendedor") for i in range(100)]}
            return {"data": [gupy(200, "Eletrotécnico", "Origem Energia: polo"),
                             gupy(201, "Eletricista", applicationDeadline="2020-01-01T00:00:00Z")]}

        vagas = fontes.buscar_gupy(obter)
        self.assertEqual([v["id"] for v in vagas], ["gupy-200"])
        self.assertEqual(vagas[0]["empresa"], "Origem Energia")
        self.assertEqual(vagas[0]["local"], "Maceió/AL")
        self.assertEqual(vagas[0]["descricao"], "Texto da vaga")
        self.assertEqual(pedidos[1]["offset"], 100)

    def test_resposta_vazia_conta_como_falha_sem_derrubar_a_outra(self):
        def obter(url, params):
            if url == fontes.GUPY_URL:
                return {"data": []}
            return {"items": [{"requisitionList": [{"Id": "1", "Title": "Advogado", "PrimaryLocation": "MACEIO, AL, Brazil"}]}]}

        vagas, problemas = fontes.buscar_fontes(lambda _: None, obter)
        self.assertEqual(vagas, [])
        self.assertEqual(problemas, ["A busca na Gupy falhou."])


if __name__ == "__main__":
    unittest.main()
