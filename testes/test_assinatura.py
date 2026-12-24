"""A mesma vaga vinda de fontes diferentes não pode entrar duas vezes."""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from google import genai  # noqa: F401
except ImportError:  # a comparação não usa a biblioteca do Gemini
    google = types.ModuleType("google")
    google.genai = types.ModuleType("google.genai")
    google.genai.types = None
    sys.modules.update({"google": google, "google.genai": google.genai})
from buscar_vagas import assinatura  # noqa: E402


class Assinatura(unittest.TestCase):
    def test_mesma_vaga_em_duas_fontes(self):
        self.assertEqual(
            assinatura("TECNICO PLANEJAMENTO", "VINCI Energies", "Pilar, AL"),
            assinatura("Técnico Planejamento", "VINCI Energies e suas marcas de atuação", "Pilar/AL"),
        )

    def test_cidades_diferentes_continuam_separadas(self):
        self.assertNotEqual(assinatura("Cargo", "E", "Pilar/AL"), assinatura("Cargo", "E", "Maceió/AL"))


if __name__ == "__main__":
    unittest.main()
