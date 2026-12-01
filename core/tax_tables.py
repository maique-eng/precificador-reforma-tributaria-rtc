from typing import Dict, Any, Optional, Tuple

VERSAO_TABELA_TRIBUTARIA = "LC 214/2025 + Estrutura API RFB v1.7.3 (Regime Regular) / v1.0.2 (Simples Nacional)"
DATA_ATUALIZACAO_PARAMETROS = "2026-12-01"

# Cronograma Oficial de Transição (EC 132/2023 e LC 214/2025)
# Em 2026: Teste (CBS 0,9% e IBS 0,1% = 1,0%, compensáveis com PIS/COFINS)
# Em 2027: Entrada cheia da CBS (extinção PIS/COFINS), entrada do IS, IBS ainda em 0,1% (0,05% UF + 0,05% Mun)
# De 2029 a 2032: Redução gradual de ICMS e ISS (10% em 2029, 20% em 2030, 30% em 2031, 40% em 2032) e elevação proporcional do IBS
# Em 2033: Extinção total de ICMS/ISS e vigência integral de CBS + IBS
CRONOGRAMA_TRANSICAO: Dict[int, Dict[str, Any]] = {
    2026: {
        "descricao": "Ano-Teste (Alíquotas de Teste Compensáveis)",
        "oficial": True,
        "cbs_teste_pct": 0.90,
        "ibs_uf_teste_pct": 0.05,
        "ibs_mun_teste_pct": 0.05,
        "fator_ibs": 0.0,            # Usa alíquota fixa de teste 0.10%
        "fator_cbs": 0.0,            # Usa alíquota fixa de teste 0.90%
        "fator_pis_cofins": 1.0,     # PIS/COFINS vigentes (compensáveis com teste)
        "fator_icms_iss": 1.0,       # ICMS/ISS integrais
        "is_vigente": False,         # IS inicia em 2027
        "nota": "Alíquotas oficiais de teste (0,9% CBS + 0,1% IBS). Compensáveis com PIS/COFINS."
    },
    2027: {
        "descricao": "Entrada da CBS Cheia + IS + Extinção PIS/COFINS",
        "oficial": True,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": 0.05,
        "ibs_mun_teste_pct": 0.05,
        "fator_ibs": 0.0,            # IBS permanece 0,1% (0,05% UF + 0,05% Mun) em 2027 e 2028
        "fator_cbs": 1.0,            # CBS entra com alíquota cheia (estimada ~8,80%)
        "fator_pis_cofins": 0.0,     # PIS/COFINS extintos
        "fator_icms_iss": 1.0,       # ICMS/ISS ainda 100% vigentes
        "is_vigente": True,          # Imposto Seletivo entra em vigor
        "nota": "CBS cheia + IS em vigor; PIS/COFINS extintos; IBS de 0,10% (oficial); ICMS/ISS ainda 100%."
    },
    2028: {
        "descricao": "Manutenção CBS Cheia + IS + IBS 0,10% + ICMS/ISS 100%",
        "oficial": True,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": 0.05,
        "ibs_mun_teste_pct": 0.05,
        "fator_ibs": 0.0,
        "fator_cbs": 1.0,
        "fator_pis_cofins": 0.0,
        "fator_icms_iss": 1.0,
        "is_vigente": True,
        "nota": "Mesma estrutura de 2027: CBS cheia, IS vigente, IBS 0,10% (oficial) e ICMS/ISS 100%."
    },
    2029: {
        "descricao": "Início Transição IBS (10%) / Redução ICMS-ISS (-10%)",
        "oficial": False,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": None,
        "ibs_mun_teste_pct": None,
        "fator_ibs": 0.10,
        "fator_cbs": 1.0,
        "fator_pis_cofins": 0.0,
        "fator_icms_iss": 0.90,
        "is_vigente": True,
        "nota": "Transição gradual: 10% do IBS pleno e 90% dos antigos ICMS/ISS."
    },
    2030: {
        "descricao": "Transição IBS (20%) / Redução ICMS-ISS (-20%)",
        "oficial": False,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": None,
        "ibs_mun_teste_pct": None,
        "fator_ibs": 0.20,
        "fator_cbs": 1.0,
        "fator_pis_cofins": 0.0,
        "fator_icms_iss": 0.80,
        "is_vigente": True,
        "nota": "Transição gradual: 20% do IBS pleno e 80% dos antigos ICMS/ISS."
    },
    2031: {
        "descricao": "Transição IBS (30%) / Redução ICMS-ISS (-30%)",
        "oficial": False,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": None,
        "ibs_mun_teste_pct": None,
        "fator_ibs": 0.30,
        "fator_cbs": 1.0,
        "fator_pis_cofins": 0.0,
        "fator_icms_iss": 0.70,
        "is_vigente": True,
        "nota": "Transição gradual: 30% do IBS pleno e 70% dos antigos ICMS/ISS."
    },
    2032: {
        "descricao": "Transição IBS (40%) / Redução ICMS-ISS (-40%)",
        "oficial": False,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": None,
        "ibs_mun_teste_pct": None,
        "fator_ibs": 0.40,
        "fator_cbs": 1.0,
        "fator_pis_cofins": 0.0,
        "fator_icms_iss": 0.60,
        "is_vigente": True,
        "nota": "Último ano de transição: 40% do IBS pleno e 60% dos antigos ICMS/ISS."
    },
    2033: {
        "descricao": "Sistema Definitivo Pleno (100% CBS + 100% IBS + IS)",
        "oficial": False,
        "cbs_teste_pct": None,
        "ibs_uf_teste_pct": None,
        "ibs_mun_teste_pct": None,
        "fator_ibs": 1.0,
        "fator_cbs": 1.0,
        "fator_pis_cofins": 0.0,
        "fator_icms_iss": 0.0,
        "is_vigente": True,
        "nota": "Extinção definitiva de ICMS, ISS, PIS e COFINS. Vigência plena do IVA Dual + IS."
    }
}

# Catálogo de CST e cClassTrib alinhado aos exemplos e tabelas da API RFB (calculadora-rtc-regime-regular)
TABELA_CLASSIFICACAO_TRIBUTARIA: Dict[str, Dict[str, Any]] = {
    "000001": {
        "cst": "000",
        "descricao": "Tributação Integral Padrão (Regra Geral)",
        "reducao_cbs": 0.0,
        "reducao_ibs": 0.0,
        "is_aplicavel": False,
        "fundamento": "LC 214/2025 - Regra Geral"
    },
    "200003": {
        "cst": "200",
        "descricao": "Cesta Básica Nacional de Alimentos (Alíquota Zero - Redução 100%)",
        "reducao_cbs": 100.0,
        "reducao_ibs": 100.0,
        "is_aplicavel": False,
        "fundamento": "LC 214/2025, Anexo I (ex: Arroz NCM 10063021)"
    },
    "200028": {
        "cst": "200",
        "descricao": "Serviços de Educação e Saúde (Redução de 60%)",
        "reducao_cbs": 60.0,
        "reducao_ibs": 60.0,
        "is_aplicavel": False,
        "fundamento": "LC 214/2025, Anexo II / III (ex: NBS 122011200)"
    },
    "200034": {
        "cst": "200",
        "descricao": "Insumos Agropecuários / Alimentos In Natura (Redução de 60%)",
        "reducao_cbs": 60.0,
        "reducao_ibs": 60.0,
        "is_aplicavel": False,
        "fundamento": "LC 214/2025, Anexos IV a IX"
    },
    "200040": {
        "cst": "200",
        "descricao": "Profissionais Liberais / Regulamentados (Redução de 30%)",
        "reducao_cbs": 30.0,
        "reducao_ibs": 30.0,
        "is_aplicavel": False,
        "fundamento": "LC 214/2025, Art. 127"
    },
    "000010": {
        "cst": "000",
        "descricao": "Produto Sujeito ao Imposto Seletivo (Bebidas Alcoólicas/Açucaradas, Fumo, Veículos Poluentes)",
        "reducao_cbs": 0.0,
        "reducao_ibs": 0.0,
        "is_aplicavel": True,
        "aliq_is_sugerida": 10.0,
        "fundamento": "LC 214/2025, Livro II (Imposto Seletivo)"
    },
    "410001": {
        "cst": "410",
        "descricao": "Imunidade / Não Incidência / Exportação",
        "reducao_cbs": 100.0,
        "reducao_ibs": 100.0,
        "is_aplicavel": False,
        "fundamento": "CF/88 e LC 214/2025"
    }
}

# Mapeamento de NCMs de referência (baseado nos exemplos da documentação RFB e Anexos LC 214/2025)
TABELA_NCM_REFERENCIA: Dict[str, Dict[str, Any]] = {
    "10063021": {
        "descricao": "Arroz semibranqueado ou branqueado (Cesta Básica)",
        "cst": "200",
        "c_class_trib": "200003",
        "sujeito_is": False,
        "aliq_is_default": 0.0
    },
    "22030000": {
        "descricao": "Cervejas de malte (Sujeito a Imposto Seletivo)",
        "cst": "000",
        "c_class_trib": "000010",
        "sujeito_is": True,
        "aliq_is_default": 10.0
    },
    "24022000": {
        "descricao": "Cigarros contendo fumo (Sujeito a Imposto Seletivo)",
        "cst": "000",
        "c_class_trib": "000010",
        "sujeito_is": True,
        "aliq_is_default": 25.0
    },
    "30049099": {
        "descricao": "Medicamentos (Redução de 60%)",
        "cst": "200",
        "c_class_trib": "200028",
        "sujeito_is": False,
        "aliq_is_default": 0.0
    },
    "87032310": {
        "descricao": "Automóveis de passageiros (Tributação Padrão + IS conforme eficiência)",
        "cst": "000",
        "c_class_trib": "000010",
        "sujeito_is": True,
        "aliq_is_default": 5.0
    }
}

def consultar_ncm_local(ncm: str) -> Optional[Dict[str, Any]]:
    ncm_limpo = "".join(filter(str.isdigit, ncm or ""))
    return TABELA_NCM_REFERENCIA.get(ncm_limpo)

def consultar_class_trib_local(c_class_trib: str) -> Optional[Dict[str, Any]]:
    cod = (c_class_trib or "").strip()
    return TABELA_CLASSIFICACAO_TRIBUTARIA.get(cod)
