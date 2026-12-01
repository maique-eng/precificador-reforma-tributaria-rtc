import json
import urllib.request
import urllib.error
from typing import Optional, Dict, Any
from core.models import ProdutoInput, ParametrosReformaInput, RegimeTributario

class ReceitaFederalAPIClient:
    """
    Cliente de integração com os microserviços oficiais da Receita Federal (Java / Spring Boot):
    - Regime Regular: http://localhost:8080/api/calculadora
    - Simples Nacional: http://localhost:8082/api
    
    Implementa fallback seguro para o motor local documentado na LC 214/2025 caso os containers
    Java não estejam ativos na máquina do usuário.
    """
    def __init__(self, url_regime_regular: str = "http://localhost:8080/api/calculadora",
                 url_simples_nacional: str = "http://localhost:8082/api",
                 timeout: float = 2.0):
        self.url_regime_regular = url_regime_regular.rstrip("/")
        self.url_simples_nacional = url_simples_nacional.rstrip("/")
        self.timeout = timeout

    def verificar_disponibilidade(self) -> Dict[str, bool]:
        status = {"regime_regular": False, "simples_nacional": False}
        try:
            req = urllib.request.Request(f"{self.url_regime_regular}/dados-abertos/situacoes-tributarias/cbs-ibs", method="GET")
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    status["regime_regular"] = True
        except Exception:
            pass

        try:
            req = urllib.request.Request(f"{self.url_simples_nacional}/versao", method="GET")
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    status["simples_nacional"] = True
        except Exception:
            pass

        return status

    def consultar_ncm_oficial(self, ncm: str, data_iso: str = "2027-01-01") -> Optional[Dict[str, Any]]:
        ncm_limpo = "".join(filter(str.isdigit, ncm or ""))
        if not ncm_limpo:
            return None
        try:
            url = f"{self.url_regime_regular}/dados-abertos/ncm?ncm={ncm_limpo}&data={data_iso}"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None
        return None

    def calcular_operacao_regime_regular(self, produto: ProdutoInput, params: ParametrosReformaInput,
                                         base_calculo_is: float, base_calculo_ibscbs: float) -> Optional[Dict[str, Any]]:
        """
        Envia payload no formato exato de POST /observabilidade/regime-geral (docs/exemplos.md da RFB).
        Nota: A partir de 2027, aliquotasNominais é obrigatório na API da RFB; em 2026 é proibido.
        """
        dh_fato_gerador = f"{params.ano_simulacao}-06-15T10:00:00-03:00"
        item_payload: Dict[str, Any] = {
            "numero": 1,
            "cst": produto.cst,
            "cClassTrib": produto.c_class_trib,
            "baseCalculo": round(base_calculo_ibscbs, 2),
            "quantidade": produto.quantidade,
            "unidade": produto.unidade
        }
        if produto.ncm:
            item_payload["ncm"] = "".join(filter(str.isdigit, produto.ncm))
        if produto.nbs:
            item_payload["nbs"] = "".join(filter(str.isdigit, produto.nbs))

        if params.sujeito_is and params.ano_simulacao >= 2027:
            item_payload["impostoSeletivo"] = {
                "cst": "000",
                "cClassTrib": produto.c_class_trib,
                "baseCalculo": round(base_calculo_is, 2),
                "quantidade": produto.quantidade,
                "unidade": produto.unidade
            }
            if params.valor_is_especifico > 0:
                item_payload["impostoSeletivo"]["impostoInformado"] = round(params.valor_is_especifico * produto.quantidade, 2)

        if params.ano_simulacao >= 2027:
            aliq_nom: Dict[str, Any] = {
                "cbs": round(params.aliq_cbs_nominal, 4),
                "ibsEstadual": round(params.aliq_ibs_uf_nominal, 4),
                "ibsMunicipal": round(params.aliq_ibs_mun_nominal, 4)
            }
            if params.sujeito_is and params.aliq_is_ad_valorem > 0:
                aliq_nom["impostoSeletivo"] = {"adValorem": round(params.aliq_is_ad_valorem, 4)}
            item_payload["aliquotasNominais"] = aliq_nom

        payload = {
            "id": "sim-precificacao-rtc-001",
            "versao": "1.0.0",
            "dhFatoGerador": dh_fato_gerador,
            "municipio": int("".join(filter(str.isdigit, produto.municipio_ibge)) or "2905701"),
            "uf": produto.uf_destino.upper()[:2],
            "itens": [item_payload]
        }

        try:
            data_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                f"{self.url_regime_regular}/observabilidade/regime-geral",
                data=data_bytes,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None
        return None
