"""Vagas direto das fontes das empresas: Gupy (Alagoas e remotas) e Braskem.

São consultas abertas, as mesmas que os próprios sites usam, sem chave e sem documentação:
podem mudar sem aviso. Por isso, resposta vazia ou estranha conta como falha.
Teste sem gastar cota do Gemini: python fontes_alagoas.py
"""

import html
import re
import time
import unicodedata
from datetime import datetime, timezone

import requests

GUPY_URL = "https://portal.gupy.io/api/job-search/jobs"
BRASKEM_URL = "https://epiw.fa.la1.oraclecloud.com/hcmRestApi/resources/latest/"
BRASKEM_SITE = "https://epiw.fa.la1.oraclecloud.com/hcmUI/CandidateExperience/pt-BR/sites/CX_1001/job/"
POR_PAGINA = 100
MAX_PAGINAS = 20
PAUSA = 1        # segundos entre consultas, para não pesar nos sites
TIMEOUT = 30
TERMOS_REMOTOS = ["elétrica", "eletricista", "geoprocessamento", "AutoCAD", "projetista"]

# Cargos da área, em qualquer empresa (texto já sem acentos).
CARGOS = re.compile(
    r"eletric|eletrotec|eletromec|manutencao|planejad|planejamento|\bpcm\b|projetista|cadista|"
    r"autocad|geoprocess|instrumenta|automacao|subestac|redes? de distribuicao"
)
# Nas grandes empresas do estado, qualquer cargo técnico merece avaliação.
EMPRESAS = re.compile(
    r"equatorial|origem energia|veolia|aguas do sertao|\bbrk\b|braskem|mineracao vale verde|"
    r"impacto bioenergia|vinci|\busina\b|sococo|\balgas\b"
)
CARGOS_TECNICOS = re.compile(r"tecnic|engenh|mantenedor|projet|fiscal de (obra|campo)")
# Não são vagas abertas, ou são de outra área.
IGNORAR = re.compile(
    r"aprendiz|banco de talentos|futuras oportunidades|deixe seu c|seguranca do trabalho|"
    r"enfermagem|radiologia|nutricao"
)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in texto if not unicodedata.combining(c)).lower()


def relevante(titulo, empresa):
    titulo, empresa = normalizar(titulo), normalizar(empresa)
    if IGNORAR.search(titulo):
        return False
    if CARGOS.search(titulo):
        return True
    return bool(EMPRESAS.search(empresa) and CARGOS_TECNICOS.search(titulo))


def texto_limpo(bruto):
    sem_tags = re.sub(r"<[^>]+>", " ", html.unescape(str(bruto or "")))
    return re.sub(r"\s+", " ", sem_tags).strip()


def encerrada(prazo):
    """Só descarta com prazo conhecido e já vencido."""
    try:
        fim = datetime.fromisoformat(str(prazo).replace("Z", "+00:00"))
    except ValueError:
        return False
    if fim.tzinfo is None:
        fim = fim.replace(tzinfo=timezone.utc)
    return fim < datetime.now(timezone.utc)


def baixar(url, params=None):
    resposta = requests.get(
        url, params=params, timeout=TIMEOUT, headers={"User-Agent": "radar-vagas (uso pessoal)"}
    )
    resposta.raise_for_status()
    time.sleep(PAUSA)
    return resposta.json()


def converter_gupy(v):
    # Algumas páginas têm slogan no nome: "Águas do Sertão: nosso compromisso...".
    empresa = re.split(r"[:|]| - ", str(v.get("careerPageName") or ""))[0].strip()
    cidade, estado = v.get("city") or "", v.get("state") or ""
    uf = "AL" if estado == "Alagoas" else estado
    return {
        "id": f"gupy-{v['id']}",
        "titulo": str(v.get("name") or "Sem título").strip(),
        "empresa": empresa or "Empresa não informada",
        "local": "/".join(p for p in (cidade, uf) if p) or "Não informado",
        "remoto": v.get("workplaceType") == "remote",
        "link": v.get("jobUrl") or "",
        "site": v.get("careerPageUrl") or "",
        "descricao": texto_limpo(v.get("description")),
    }


def buscar_gupy(obter=baixar):
    brutas = []
    for pagina in range(MAX_PAGINAS):
        lote = obter(GUPY_URL, {"state": "Alagoas", "limit": POR_PAGINA, "offset": pagina * POR_PAGINA})["data"]
        brutas += lote
        if len(lote) < POR_PAGINA:
            break
    if not brutas:
        raise ValueError("nenhuma vaga em Alagoas; a consulta da Gupy deve ter mudado")
    for termo in TERMOS_REMOTOS:
        brutas += obter(GUPY_URL, {"jobName": termo, "workplaceType": "remote", "limit": POR_PAGINA})["data"]

    vagas = {}
    for bruta in brutas:
        if encerrada(bruta.get("applicationDeadline")):
            continue
        vaga = converter_gupy(bruta)
        if relevante(vaga["titulo"], vaga["empresa"]):
            vagas[vaga["id"]] = vaga
    return list(vagas.values())


def buscar_braskem(obter=baixar):
    lista = obter(BRASKEM_URL + "recruitingCEJobRequisitions", {
        "onlyData": "true",
        "expand": "requisitionList.secondaryLocations",
        "finder": "findReqs;siteNumber=CX_1001,limit=200,sortBy=POSTING_DATES_DESC",
    })["items"][0]["requisitionList"]
    if not lista:
        raise ValueError("lista vazia; a consulta da Braskem deve ter mudado")

    vagas = []
    for v in lista:
        local = str(v.get("PrimaryLocation") or "")
        if not re.search(r", AL\b", local) or not relevante(v.get("Title"), "Braskem"):
            continue
        detalhe = obter(BRASKEM_URL + "recruitingCEJobRequisitionDetails", {
            "onlyData": "true",
            "expand": "all",
            "finder": f'ById;Id="{v["Id"]}",siteNumber=CX_1001',
        })["items"][0]
        partes = ("ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")
        vagas.append({
            "id": f"braskem-{v['Id']}",
            "titulo": v.get("Title") or "Sem título",
            "empresa": "Braskem",
            "local": local.split(",")[0].strip().title() + "/AL",
            "remoto": False,
            "link": BRASKEM_SITE + str(v["Id"]),
            "site": "https://www.braskem.com.br/carreira",
            "descricao": texto_limpo(" ".join(str(detalhe.get(p) or "") for p in partes)),
        })
    return vagas


def buscar_fontes(log=print, obter=baixar):
    """Uma fonte com problema não derruba as outras. Devolve (vagas, problemas)."""
    vagas, problemas = [], []
    for nome, buscar in (("Gupy", buscar_gupy), ("Braskem", buscar_braskem)):
        try:
            achadas = buscar(obter)
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, AttributeError) as erro:
            log(f"[erro] {nome}: {type(erro).__name__}: {str(erro)[:200]}")
            problemas.append(f"A busca na {nome} falhou.")
            continue
        log(f"[busca] {nome}: {len(achadas)} vagas da área")
        vagas += achadas
    return vagas, problemas


if __name__ == "__main__":
    for v in buscar_fontes()[0]:
        print(f"- {v['titulo'][:60]} | {v['empresa'][:30]} | {v['local']}{' | remota' if v['remoto'] else ''}")
