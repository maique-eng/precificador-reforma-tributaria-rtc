from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum

class RegimeTributario(str, Enum):
    SIMPLES_NACIONAL = "Simples Nacional"
    LUCRO_PRESUMIDO = "Lucro Presumido"
    LUCRO_REAL = "Lucro Real"

class ModalidadeCredito(str, Enum):
    INTEGRAL = "Crédito Integral (100%)"
    PARCIAL = "Crédito Parcial (Percentual/Proporcional)"
    SEM_CREDITO = "Sem Direito a Crédito"
    CONFORME_OPERACAO = "Automático conforme Regime/Operação Legal"

class ObjetivoPrecificacao(str, Enum):
    MANTER_LUCRO_REAIS = "A) Manter Lucro Líquido em Reais (R$)"
    MANTER_MARGEM_PCT = "B) Manter Margem Percentual (%)"
    MANTER_PRECO_ATUAL = "C) Manter Preço de Venda Atual (Analisar Impacto)"

class OrigemParametro(str, Enum):
    OFICIAL_API = "Oficial (Motor Java Receita Federal)"
    OFICIAL_TABELA = "Oficial (Tabela LC 214/2025)"
    ESTIMADO = "Estimado (Projeção de Referência)"
    MANUAL = "Manual (Informado pelo Usuário)"

@dataclass
class CenarioAtualInput:
    preco_venda_atual: float
    custo_aquisicao_bruto: float
    custo_inclui_tributos: bool = True
    aliquota_tributos_venda_pct: float = 18.0
    aliquota_credito_compra_pct: float = 12.0
    despesas_variaveis_pct: float = 0.0
    despesas_fixas_rateio_reais: float = 0.0

@dataclass
class ParametrosReformaInput:
    ano_simulacao: int = 2027
    regime_empresa: RegimeTributario = RegimeTributario.LUCRO_REAL
    regime_fornecedor: RegimeTributario = RegimeTributario.LUCRO_REAL
    simples_recolhe_por_fora: bool = False
    simples_das_aliquota_efetiva_pct: float = 6.0
    
    # Alíquotas Nominais (%)
    aliq_cbs_nominal: float = 8.80
    aliq_ibs_uf_nominal: float = 11.70
    aliq_ibs_mun_nominal: float = 6.50
    
    # Reduções de Alíquota (%) - ex: 0%, 30%, 60%, 100% (Cesta Básica)
    reducao_cbs_pct: float = 0.0
    reducao_ibs_pct: float = 0.0
    
    # Imposto Seletivo (IS)
    sujeito_is: bool = False
    aliq_is_ad_valorem: float = 0.0
    valor_is_especifico: float = 0.0
    
    # Regras de Crédito na Aquisição
    modalidade_credito: ModalidadeCredito = ModalidadeCredito.CONFORME_OPERACAO
    percentual_credito_parcial: float = 100.0
    aliq_credito_cbs_fornecedor: Optional[float] = None
    aliq_credito_ibs_uf_fornecedor: Optional[float] = None
    aliq_credito_ibs_mun_fornecedor: Optional[float] = None
    is_embutido_compra_nao_recuperavel: float = 0.0

    # Transição (2026-2032): tributos residuais antigos (ICMS/ISS/PIS/COFINS)
    aliq_residuo_tributos_antigos_venda_pct: Optional[float] = None
    aliq_residuo_credito_antigo_compra_pct: Optional[float] = None

@dataclass
class ProdutoInput:
    codigo: str = "PROD-001"
    descricao: str = "Produto Padrão"
    ncm: str = "00000000"
    nbs: str = ""
    cst: str = "000"
    c_class_trib: str = "000001"
    uf_origem: str = "BA"
    uf_destino: str = "BA"
    municipio_ibge: str = "2905701"
    quantidade: float = 1.0
    unidade: str = "UN"

@dataclass
class ResultadoCenarioAtual:
    preco_venda: float
    custo_bruto: float
    tributos_nao_recuperaveis_compra: float
    creditos_tributarios_compra: float
    custo_efetivo_liquido: float
    tributos_incidentes_venda: float
    despesas_variaveis_reais: float
    despesas_fixas_reais: float
    receita_liquida: float
    lucro_liquido: float
    margem_lucro_sobre_venda_pct: float
    margem_lucro_sobre_rec_liq_pct: float

@dataclass
class ResultadoNovoCenario:
    ano_simulacao: int
    fator_transicao_ibs_cbs: float
    fator_residuo_sistema_antigo: float
    
    custo_bruto: float
    tributos_recuperaveis_compra: float
    tributos_nao_recuperaveis_compra: float
    custo_efetivo_liquido: float
    
    base_calculo_is: float
    valor_is: float
    base_calculo_ibs_cbs: float
    
    aliq_cbs_efetiva: float
    aliq_ibs_uf_efetiva: float
    aliq_ibs_mun_efetiva: float
    
    valor_cbs: float
    valor_ibs_uf: float
    valor_ibs_mun: float
    valor_tributos_residuais_antigos: float
    total_tributos_venda: float
    
    despesas_variaveis_reais: float
    despesas_fixas_reais: float
    receita_liquida: float
    novo_preco_venda: float
    novo_lucro_liquido: float
    nova_margem_sobre_venda_pct: float
    nova_margem_sobre_rec_liq_pct: float
    
    origem_parametros: OrigemParametro
    alertas_fiscais: List[str] = field(default_factory=list)

@dataclass
class ResultadoComparativo:
    diferenca_preco_reais: float
    variacao_preco_pct: float
    diferenca_lucro_reais: float
    variacao_lucro_pct: float
    diferenca_carga_tributaria_reais: float
    variacao_carga_tributaria_pct: float
    impacto_financeiro_liquido: float

@dataclass
class SimulacaoCompletaResult:
    produto: ProdutoInput
    objetivo: ObjetivoPrecificacao
    atual: ResultadoCenarioAtual
    novo: ResultadoNovoCenario
    comparativo: ResultadoComparativo
    memoria_calculo: List[str]
    versao_tabela: str
    data_atualizacao_parametros: str
    fonte_motor: str
