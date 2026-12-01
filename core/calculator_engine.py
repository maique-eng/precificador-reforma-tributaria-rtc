from typing import List, Optional, Tuple
from core.models import (
    ProdutoInput, CenarioAtualInput, ParametrosReformaInput,
    RegimeTributario, ModalidadeCredito, ObjetivoPrecificacao, OrigemParametro,
    ResultadoCenarioAtual, ResultadoNovoCenario, ResultadoComparativo, SimulacaoCompletaResult
)
from core.tax_tables import (
    CRONOGRAMA_TRANSICAO, VERSAO_TABELA_TRIBUTARIA, DATA_ATUALIZACAO_PARAMETROS,
    consultar_class_trib_local
)
from integration.rfb_client import ReceitaFederalAPIClient


class MotorPrecificacaoRTC:
    def __init__(self, rfb_client: Optional[ReceitaFederalAPIClient] = None):
        self.rfb_client = rfb_client or ReceitaFederalAPIClient()

    def calcular_cenario_atual(self, atual: CenarioAtualInput) -> Tuple[ResultadoCenarioAtual, List[str]]:
        memoria: List[str] = []
        memoria.append("=== 1. MEMÓRIA DE CÁLCULO — CENÁRIO ATUAL ===")

        if atual.preco_venda_atual <= 0:
            raise ValueError("O preço de venda atual deve ser maior que zero.")
        if atual.custo_aquisicao_bruto < 0:
            raise ValueError("O custo de aquisição não pode ser negativo.")

        aliq_venda = atual.aliquota_tributos_venda_pct / 100.0
        aliq_cred = atual.aliquota_credito_compra_pct / 100.0
        aliq_desp_var = atual.despesas_variaveis_pct / 100.0

        # Tratamento explícito se o custo de aquisição já inclui os tributos ou foi informado líquido
        if atual.custo_inclui_tributos:
            custo_bruto = atual.custo_aquisicao_bruto
            creditos_compra = custo_bruto * aliq_cred
            tributos_nao_recup = 0.0
            custo_efetivo_liquido = custo_bruto - creditos_compra
            memoria.append(
                f"Custo de aquisição informado COM tributos embutidos: R$ {custo_bruto:.2f} | "
                f"Crédito recuperável ({atual.aliquota_credito_compra_pct:.2f}%): R$ {creditos_compra:.2f} | "
                f"Custo efetivo líquido: R$ {custo_efetivo_liquido:.2f}"
            )
        else:
            # Se o usuário informou o custo SEM tributos, não retiramos crédito novamente para evitar dupla contagem
            custo_efetivo_liquido = atual.custo_aquisicao_bruto
            creditos_compra = 0.0
            tributos_nao_recup = 0.0
            custo_bruto = custo_efetivo_liquido
            memoria.append(
                f"Custo de aquisição informado SEM tributos (já líquido): R$ {custo_efetivo_liquido:.2f}. "
                f"Nenhum crédito deduzido para evitar duplicidade."
            )

        tributos_venda = atual.preco_venda_atual * aliq_venda
        desp_var_reais = atual.preco_venda_atual * aliq_desp_var
        desp_fixa_reais = atual.despesas_fixas_rateio_reais

        receita_liquida = atual.preco_venda_atual - tributos_venda
        lucro_liquido = receita_liquida - custo_efetivo_liquido - desp_var_reais - desp_fixa_reais

        margem_sobre_venda = (lucro_liquido / atual.preco_venda_atual) * 100.0 if atual.preco_venda_atual > 0 else 0.0
        margem_sobre_rec_liq = (lucro_liquido / receita_liquida) * 100.0 if receita_liquida > 0 else 0.0

        memoria.append(
            f"Receita Bruta: R$ {atual.preco_venda_atual:.2f} (-) Tributos Venda ({atual.aliquota_tributos_venda_pct:.2f}%): "
            f"R$ {tributos_venda:.2f} = Receita Líquida: R$ {receita_liquida:.2f}"
        )
        memoria.append(
            f"Lucro Líquido Atual = Receita Líquida (R$ {receita_liquida:.2f}) - Custo Líquido (R$ {custo_efetivo_liquido:.2f}) "
            f"- Desp. Variáveis (R$ {desp_var_reais:.2f}) - Desp. Fixas (R$ {desp_fixa_reais:.2f}) = R$ {lucro_liquido:.2f} "
            f"({margem_sobre_venda:.2f}% sobre preço bruto | {margem_sobre_rec_liq:.2f}% sobre receita líquida)"
        )

        res = ResultadoCenarioAtual(
            preco_venda=atual.preco_venda_atual,
            custo_bruto=custo_bruto,
            tributos_nao_recuperaveis_compra=tributos_nao_recup,
            creditos_tributarios_compra=creditos_compra,
            custo_efetivo_liquido=custo_efetivo_liquido,
            tributos_incidentes_venda=tributos_venda,
            despesas_variaveis_reais=desp_var_reais,
            despesas_fixas_reais=desp_fixa_reais,
            receita_liquida=receita_liquida,
            lucro_liquido=lucro_liquido,
            margem_lucro_sobre_venda_pct=margem_sobre_venda,
            margem_lucro_sobre_rec_liq_pct=margem_sobre_rec_liq
        )
        return res, memoria

    def _resolver_aliquotas_efetivas(
        self, produto: ProdutoInput, params: ParametrosReformaInput, alertas: List[str]
    ) -> Tuple[float, float, float, float, float, OrigemParametro]:
        """
        Determina as alíquotas efetivas (em decimal) de:
        - CBS
        - IBS Estadual
        - IBS Municipal
        - Imposto Seletivo (ad valorem)
        - Tributos residuais antigos na venda (ICMS/ISS/PIS/COFINS conforme ano de transição)
        """
        ano_cfg = CRONOGRAMA_TRANSICAO.get(params.ano_simulacao)
        if not ano_cfg:
            raise ValueError(f"Ano de simulação {params.ano_simulacao} fora do intervalo suportado (2026 a 2033).")

        origem = OrigemParametro.OFICIAL_TABELA if ano_cfg["oficial"] else OrigemParametro.ESTIMADO

        # Verifica redução legal pelo cClassTrib se existir na tabela
        info_class = consultar_class_trib_local(produto.c_class_trib)
        red_cbs = params.reducao_cbs_pct / 100.0
        red_ibs = params.reducao_ibs_pct / 100.0
        if info_class and params.reducao_cbs_pct == 0.0 and params.reducao_ibs_pct == 0.0:
            if info_class["reducao_cbs"] > 0 or info_class["reducao_ibs"] > 0:
                red_cbs = info_class["reducao_cbs"] / 100.0
                red_ibs = info_class["reducao_ibs"] / 100.0
                alertas.append(
                    f"Redução legal aplicada via cClassTrib {produto.c_class_trib} ({info_class['descricao']}): "
                    f"CBS -{info_class['reducao_cbs']:.0f}%, IBS -{info_class['reducao_ibs']:.0f}%."
                )

        # 1. Alíquota CBS Efetiva
        if ano_cfg["cbs_teste_pct"] is not None:
            aliq_cbs_ef = (ano_cfg["cbs_teste_pct"] / 100.0) * (1.0 - red_cbs)
        else:
            aliq_cbs_ef = (params.aliq_cbs_nominal / 100.0) * ano_cfg["fator_cbs"] * (1.0 - red_cbs)

        # 2. Alíquotas IBS Estadual e Municipal Efetivas
        if ano_cfg["ibs_uf_teste_pct"] is not None and ano_cfg["ibs_mun_teste_pct"] is not None:
            aliq_ibs_uf_ef = (ano_cfg["ibs_uf_teste_pct"] / 100.0) * (1.0 - red_ibs)
            aliq_ibs_mun_ef = (ano_cfg["ibs_mun_teste_pct"] / 100.0) * (1.0 - red_ibs)
        else:
            aliq_ibs_uf_ef = (params.aliq_ibs_uf_nominal / 100.0) * ano_cfg["fator_ibs"] * (1.0 - red_ibs)
            aliq_ibs_mun_ef = (params.aliq_ibs_mun_nominal / 100.0) * ano_cfg["fator_ibs"] * (1.0 - red_ibs)

        # 3. Imposto Seletivo (IS) - vigente a partir de 2027
        if params.sujeito_is and ano_cfg["is_vigente"]:
            aliq_is_ef = params.aliq_is_ad_valorem / 100.0
        else:
            aliq_is_ef = 0.0
            if params.sujeito_is and not ano_cfg["is_vigente"]:
                alertas.append("Imposto Seletivo (IS) não entra em vigor em 2026 (início legal em 2027). Zerado nesta simulação.")

        # Regras específicas para Simples Nacional
        if params.regime_empresa == RegimeTributario.SIMPLES_NACIONAL:
            if not params.simples_recolhe_por_fora:
                # No Simples Nacional padrão (DAS unificado), a empresa não recolhe IBS/CBS pelo regime regular por fora,
                # mas sim dentro do DAS conforme anexo (exceto se sujeita ao IS como fabricante/importador).
                alertas.append(
                    "Empresa no Simples Nacional (DAS Unificado): não aplica alíquotas regulares de IBS/CBS por fora. "
                    "Aplicada alíquota efetiva do DAS informada."
                )
                aliq_cbs_ef = 0.0
                aliq_ibs_uf_ef = 0.0
                aliq_ibs_mun_ef = 0.0
            else:
                alertas.append(
                    "Empresa no Simples Nacional (Opção Híbrida / Por Fora): recolhe IBS e CBS pelo regime regular "
                    "para transferir crédito integral aos clientes B2B."
                )

        return aliq_cbs_ef, aliq_ibs_uf_ef, aliq_ibs_mun_ef, aliq_is_ef, ano_cfg["fator_icms_iss"], origem

    def _calcular_custo_e_creditos_reforma(
        self, atual: CenarioAtualInput, params: ParametrosReformaInput,
        aliq_cbs_ef: float, aliq_ibs_uf_ef: float, aliq_ibs_mun_ef: float,
        fator_icms_iss: float, alertas: List[str], memoria: List[str]
    ) -> Tuple[float, float, float, float]:
        """
        Calcula: (custo_bruto, tributos_recuperaveis, tributos_nao_recuperaveis, custo_efetivo_liquido)
        Respeitando as regras legais de crédito financeiro (LC 214/2025):
        - Imposto Seletivo (IS) embutido na aquisição NUNCA gera crédito.
        - Empresa do Simples Nacional (DAS unificado) NÃO apropria crédito de IBS/CBS na entrada.
        - Compra de fornecedor do Simples Nacional (DAS unificado) gera crédito limitado à alíquota efetivamente paga no DAS,
          nunca a alíquota cheia do regime regular!
        """
        custo_informado = atual.custo_aquisicao_bruto
        is_nao_recup = params.is_embutido_compra_nao_recuperavel

        # Se o usuário informou o custo JÁ SEM IMPOSTOS (líquido):
        if not atual.custo_inclui_tributos:
            custo_efetivo_liquido = custo_informado + is_nao_recup
            memoria.append(
                f"Custo informado SEM tributos: R$ {custo_informado:.2f} (+) IS não recuperável: R$ {is_nao_recup:.2f} "
                f"= Custo Efetivo Líquido: R$ {custo_efetivo_liquido:.2f} (sem nova retirada de créditos)."
            )
            return custo_efetivo_liquido, 0.0, is_nao_recup, custo_efetivo_liquido

        # Caso o custo informado INCLUA tributos (nota fiscal de compra):
        # 1. Verifica impedimento legal por regime da empresa adquirente
        modalidade = params.modalidade_credito
        if params.regime_empresa == RegimeTributario.SIMPLES_NACIONAL and not params.simples_recolhe_por_fora:
            if modalidade in (ModalidadeCredito.INTEGRAL, ModalidadeCredito.PARCIAL):
                alertas.append(
                    "BLOQUEIO LEGAL: Empresa no Simples Nacional (DAS unificado) não tem direito a crédito financeiro "
                    "de IBS/CBS nas aquisições (LC 214/2025). Crédito ajustado para R$ 0,00."
                )
            modalidade = ModalidadeCredito.SEM_CREDITO

        # 2. Determina as alíquotas de crédito destacadas pelo fornecedor
        aliq_cred_cbs = (params.aliq_credito_cbs_fornecedor / 100.0) if params.aliq_credito_cbs_fornecedor is not None else aliq_cbs_ef
        aliq_cred_ibs_uf = (params.aliq_credito_ibs_uf_fornecedor / 100.0) if params.aliq_credito_ibs_uf_fornecedor is not None else aliq_ibs_uf_ef
        aliq_cred_ibs_mun = (params.aliq_credito_ibs_mun_fornecedor / 100.0) if params.aliq_credito_ibs_mun_fornecedor is not None else aliq_ibs_mun_ef

        if params.regime_fornecedor == RegimeTributario.SIMPLES_NACIONAL and not params.simples_recolhe_por_fora:
            if modalidade == ModalidadeCredito.INTEGRAL:
                alertas.append(
                    "AJUSTE LEGAL: Fornecedor do Simples Nacional (DAS unificado) não transfere crédito integral de regime regular, "
                    "apenas o percentual efetivo recolhido no DAS."
                )
            if params.aliq_credito_cbs_fornecedor is None and params.aliq_credito_ibs_uf_fornecedor is None:
                # Estima crédito limitado do DAS (ex: ~2.5% a 4% distribuído)
                aliq_cred_cbs = min(aliq_cred_cbs, 0.015)
                aliq_cred_ibs_uf = min(aliq_cred_ibs_uf, 0.015)
                aliq_cred_ibs_mun = min(aliq_cred_ibs_mun, 0.005)

        aliq_total_ibscbs_fornecedor = aliq_cred_cbs + aliq_cred_ibs_uf + aliq_cred_ibs_mun

        # Base líquida da nota do fornecedor (lembrando que IBS/CBS incidem POR FORA sobre a base líquida do fornecedor)
        # Se a nota fiscal totalizou Custo_Bruto = Base_Fornecedor * (1 + aliq_ibscbs_fornecedor) + IS_embutido:
        custo_sem_is = max(0.0, custo_informado - is_nao_recup)
        base_fornecedor = custo_sem_is / (1.0 + aliq_total_ibscbs_fornecedor) if aliq_total_ibscbs_fornecedor > 0 else custo_sem_is
        tributo_ibscbs_destacado_nota = custo_sem_is - base_fornecedor

        # Crédito residual do sistema antigo durante a transição (2026-2032)
        if params.aliq_residuo_credito_antigo_compra_pct is not None:
            aliq_cred_antigo_ef = params.aliq_residuo_credito_antigo_compra_pct / 100.0
        else:
            # Proporcional ao fator residual de ICMS/ISS (PIS/COFINS zeram a partir de 2027)
            fator_antigo = 1.0 if params.ano_simulacao == 2026 else fator_icms_iss * 0.65
            aliq_cred_antigo_ef = (atual.aliquota_credito_compra_pct / 100.0) * fator_antigo

        credito_antigo_residual = base_fornecedor * aliq_cred_antigo_ef

        if modalidade == ModalidadeCredito.SEM_CREDITO:
            fator_aproveitamento = 0.0
        elif modalidade == ModalidadeCredito.PARCIAL:
            fator_aproveitamento = max(0.0, min(1.0, params.percentual_credito_parcial / 100.0))
        else:
            # INTEGRAL ou CONFORME_OPERACAO
            fator_aproveitamento = 1.0

        credito_ibscbs_recuperavel = tributo_ibscbs_destacado_nota * fator_aproveitamento
        tributos_recuperaveis = credito_ibscbs_recuperavel + credito_antigo_residual
        tributos_nao_recuperaveis = is_nao_recup + (tributo_ibscbs_destacado_nota - credito_ibscbs_recuperavel)
        custo_efetivo_liquido = custo_informado - tributos_recuperaveis

        memoria.append(
            f"Custo Bruto Nota: R$ {custo_informado:.2f} | Base Líquida Fornecedor: R$ {base_fornecedor:.2f} | "
            f"IBS/CBS Destacado: R$ {tributo_ibscbs_destacado_nota:.2f} (Aproveitamento: {fator_aproveitamento*100:.0f}% = R$ {credito_ibscbs_recuperavel:.2f})"
        )
        if credito_antigo_residual > 0:
            memoria.append(f"Crédito Residual Sistema Antigo (Transição): R$ {credito_antigo_residual:.2f}")
        if tributos_nao_recuperaveis > 0:
            memoria.append(f"Tributos Não Recuperáveis na Compra (IS / Parcela não creditável): R$ {tributos_nao_recuperaveis:.2f}")
        memoria.append(f"Custo Efetivo Líquido após Créditos: R$ {custo_efetivo_liquido:.2f}")

        return custo_informado, tributos_recuperaveis, tributos_nao_recuperaveis, custo_efetivo_liquido

    def simular(
        self,
        produto: ProdutoInput,
        atual_in: CenarioAtualInput,
        reforma_in: ParametrosReformaInput,
        objetivo: ObjetivoPrecificacao,
        tentar_api_rfb: bool = True
    ) -> SimulacaoCompletaResult:
        res_atual, memoria = self.calcular_cenario_atual(atual_in)
        alertas: List[str] = []

        memoria.append("")
        memoria.append(f"=== 2. MEMÓRIA DE CÁLCULO — NOVO CENÁRIO ({reforma_in.ano_simulacao} | {reforma_in.regime_empresa.value}) ===")

        ano_cfg = CRONOGRAMA_TRANSICAO[reforma_in.ano_simulacao]
        memoria.append(f"Fase da Transição: {ano_cfg['descricao']} — {ano_cfg['nota']}")

        aliq_cbs_ef, aliq_ibs_uf_ef, aliq_ibs_mun_ef, aliq_is_ef, fator_icms_iss, origem = self._resolver_aliquotas_efetivas(
            produto, reforma_in, alertas
        )

        custo_bruto_novo, trib_recup, trib_nao_recup, custo_liq_novo = self._calcular_custo_e_creditos_reforma(
            atual_in, reforma_in, aliq_cbs_ef, aliq_ibs_uf_ef, aliq_ibs_mun_ef, fator_icms_iss, alertas, memoria
        )

        # Tributos residuais antigos incidentes na venda durante transição (2026-2032)
        if reforma_in.regime_empresa == RegimeTributario.SIMPLES_NACIONAL and not reforma_in.simples_recolhe_por_fora:
            aliq_antigo_venda_ef = reforma_in.simples_das_aliquota_efetiva_pct / 100.0
        elif reforma_in.aliq_residuo_tributos_antigos_venda_pct is not None:
            aliq_antigo_venda_ef = reforma_in.aliq_residuo_tributos_antigos_venda_pct / 100.0
        else:
            # Em 2026: 100% dos tributos antigos (com compensação de 1% do teste).
            # Em 2027-2028: PIS/COFINS extintos (~20% da carga antiga), resta ICMS/ISS (~80% da carga antiga).
            # Em 2029-2032: ICMS/ISS caem 10% ao ano.
            if reforma_in.ano_simulacao == 2026:
                aliq_antigo_venda_ef = max(0.0, (atual_in.aliquota_tributos_venda_pct / 100.0) - 0.01)
            else:
                proporcao_icms_iss_na_carga_antiga = 0.80
                aliq_antigo_venda_ef = (atual_in.aliquota_tributos_venda_pct / 100.0) * proporcao_icms_iss_na_carga_antiga * fator_icms_iss

        aliq_desp_var = atual_in.despesas_variaveis_pct / 100.0
        desp_fixa = atual_in.despesas_fixas_rateio_reais
        is_especifico = reforma_in.valor_is_especifico if (reforma_in.sujeito_is and ano_cfg["is_vigente"]) else 0.0

        # ==============================================================================
        # MODELAGEM ALGÉBRICA EXATA (LC 214/2025 - BASE DE CÁLCULO UNIFICADA):
        # Conforme docs/exemplos.md da Receita Federal:
        # 1. Preço de Venda Final ao Consumidor = P
        # 2. Tributos antigos residuais (ICMS/ISS por dentro) = P * aliq_antigo_venda_ef
        # 3. Base de Cálculo do Imposto Seletivo (baseIS) = P - Tributos_Antigos - Valor_IS - Valor_CBS - Valor_IBS
        #    (ou seja, o valor líquido da operação sem tributos)
        # 4. Valor do IS = baseIS * aliq_is_ef + is_especifico
        # 5. Base de Cálculo de CBS e IBS (baseRG) = baseIS + Valor_IS  <-- REGRA OFICIAL LC 214/2025!
        #    (O Imposto Seletivo integra a base de cálculo do IBS e da CBS!)
        # 6. Valor CBS = baseRG * aliq_cbs_ef
        # 7. Valor IBS_UF = baseRG * aliq_ibs_uf_ef
        # 8. Valor IBS_Mun = baseRG * aliq_ibs_mun_ef
        # 9. Receita Líquida da Empresa (valor que sobra para pagar custos, despesas e lucro) = baseIS
        # ==============================================================================

        aliq_ibscbs_total = aliq_cbs_ef + aliq_ibs_uf_ef + aliq_ibs_mun_ef

        # Relação exata entre Preço Final (P) e Receita Líquida / Base IS (B_is):
        # P = B_is + IS + CBS + IBS + P * aliq_antigo_venda_ef
        # Como IS = B_is * aliq_is_ef + is_especifico
        # E CBS + IBS = (B_is + IS) * aliq_ibscbs_total = (B_is * (1 + aliq_is_ef) + is_especifico) * aliq_ibscbs_total
        # Logo:
        # P * (1 - aliq_antigo_venda_ef) = B_is * [ 1 + aliq_is_ef + (1 + aliq_is_ef) * aliq_ibscbs_total ] + is_especifico * (1 + aliq_ibscbs_total)
        # P * (1 - aliq_antigo_venda_ef) = B_is * (1 + aliq_is_ef) * (1 + aliq_ibscbs_total) + is_especifico * (1 + aliq_ibscbs_total)

        fator_por_fora = (1.0 + aliq_is_ef) * (1.0 + aliq_ibscbs_total)
        fator_por_dentro = 1.0 - aliq_antigo_venda_ef

        if fator_por_dentro <= 0:
            raise ValueError("A soma das alíquotas por dentro (residuais/DAS) não pode ser >= 100%.")

        if objetivo == ObjetivoPrecificacao.MANTER_LUCRO_REAIS:
            # Queremos: Lucro_Novo == res_atual.lucro_liquido
            # Sabemos que: Lucro_Novo = B_is - custo_liq_novo - (P * aliq_desp_var) - desp_fixa
            # Substituindo P = (B_is * fator_por_fora + is_especifico * (1 + aliq_ibscbs_total)) / fator_por_dentro:
            # Lucro_Novo = B_is * [ 1 - aliq_desp_var * (fator_por_fora / fator_por_dentro) ]
            #              - custo_liq_novo - desp_fixa - aliq_desp_var * (is_especifico * (1 + aliq_ibscbs_total) / fator_por_dentro)
            coef_b_is = 1.0 - aliq_desp_var * (fator_por_fora / fator_por_dentro)
            if coef_b_is <= 0:
                raise ValueError("Despesas variáveis incompatíveis com a carga tributária.")
            const_desp_is = aliq_desp_var * (is_especifico * (1.0 + aliq_ibscbs_total) / fator_por_dentro)
            base_is = (res_atual.lucro_liquido + custo_liq_novo + desp_fixa + const_desp_is) / coef_b_is
            novo_preco = (base_is * fator_por_fora + is_especifico * (1.0 + aliq_ibscbs_total)) / fator_por_dentro

        elif objetivo == ObjetivoPrecificacao.MANTER_MARGEM_PCT:
            # Preserva a mesma margem líquida percentual sobre a Receita Líquida (B_is)
            margem_alvo = res_atual.margem_lucro_sobre_rec_liq_pct / 100.0
            # Lucro_Novo = margem_alvo * B_is
            # B_is - custo_liq_novo - P * aliq_desp_var - desp_fixa = margem_alvo * B_is
            coef_b_is = (1.0 - margem_alvo) - aliq_desp_var * (fator_por_fora / fator_por_dentro)
            if coef_b_is <= 0:
                raise ValueError("Margem desejada + despesas variáveis excedem 100% da receita líquida.")
            const_desp_is = aliq_desp_var * (is_especifico * (1.0 + aliq_ibscbs_total) / fator_por_dentro)
            base_is = (custo_liq_novo + desp_fixa + const_desp_is) / coef_b_is
            novo_preco = (base_is * fator_por_fora + is_especifico * (1.0 + aliq_ibscbs_total)) / fator_por_dentro

        else:
            # C) MANTER_PRECO_ATUAL: P = res_atual.preco_venda
            novo_preco = res_atual.preco_venda
            base_is = (novo_preco * fator_por_dentro - is_especifico * (1.0 + aliq_ibscbs_total)) / fator_por_fora

        # Apuração dos valores finais de cada tributo a partir da Base IS encontrada
        valor_is = base_is * aliq_is_ef + is_especifico
        base_ibscbs = base_is + valor_is  # Regra LC 214/2025: IS compõe a base de IBS e CBS
        valor_cbs = base_ibscbs * aliq_cbs_ef
        valor_ibs_uf = base_ibscbs * aliq_ibs_uf_ef
        valor_ibs_mun = base_ibscbs * aliq_ibs_mun_ef
        valor_antigos_residuais = novo_preco * aliq_antigo_venda_ef

        total_tributos_venda = valor_is + valor_cbs + valor_ibs_uf + valor_ibs_mun + valor_antigos_residuais
        desp_var_nova = novo_preco * aliq_desp_var
        receita_liquida_nova = base_is
        novo_lucro = receita_liquida_nova - custo_liq_novo - desp_var_nova - desp_fixa

        nova_margem_venda = (novo_lucro / novo_preco) * 100.0 if novo_preco > 0 else 0.0
        nova_margem_rec_liq = (novo_lucro / receita_liquida_nova) * 100.0 if receita_liquida_nova > 0 else 0.0

        # Tenta validar/consultar o motor oficial da Receita Federal caso esteja rodando localmente
        fonte_motor = "Motor Algébrico Local (Documentado pela LC 214/2025)"
        if tentar_api_rfb and reforma_in.regime_empresa != RegimeTributario.SIMPLES_NACIONAL:
            resp_rfb = self.rfb_client.calcular_operacao_regime_regular(
                produto=produto,
                params=reforma_in,
                base_calculo_is=base_is,
                base_calculo_ibscbs=base_ibscbs
            )
            if resp_rfb and "objetos" in resp_rfb:
                fonte_motor = "Integrado à API Oficial RFB (localhost:8080) + Precificação Local"
                origem = OrigemParametro.OFICIAL_API
                obj0 = resp_rfb["objetos"][0]
                if obj0.get("estadoItem") == "INCONSISTENCIA_ENTRADA":
                    for err in obj0.get("erros", []):
                        alertas.append(f"Alerta API RFB [{err.get('code')}]: {err.get('detail')}")

        memoria.append(f"Base de Cálculo IS / Receita Líquida: R$ {base_is:.2f}")
        if valor_is > 0:
            memoria.append(
                f"Imposto Seletivo (IS): R$ {valor_is:.2f} -> Integra a Base de IBS/CBS (Base Unificada = R$ {base_ibscbs:.2f})"
            )
        memoria.append(
            f"CBS ({aliq_cbs_ef*100:.2f}%): R$ {valor_cbs:.2f} | "
            f"IBS Estadual ({aliq_ibs_uf_ef*100:.2f}%): R$ {valor_ibs_uf:.2f} | "
            f"IBS Municipal ({aliq_ibs_mun_ef*100:.2f}%): R$ {valor_ibs_mun:.2f}"
        )
        if valor_antigos_residuais > 0:
            memoria.append(f"Tributos Residuais Antigos / DAS ({aliq_antigo_venda_ef*100:.2f}%): R$ {valor_antigos_residuais:.2f}")
        memoria.append(
            f"Total Tributos na Venda: R$ {total_tributos_venda:.2f} | Novo Preço Final: R$ {novo_preco:.2f} | "
            f"Novo Lucro Líquido: R$ {novo_lucro:.2f}"
        )

        res_novo = ResultadoNovoCenario(
            ano_simulacao=reforma_in.ano_simulacao,
            fator_transicao_ibs_cbs=ano_cfg["fator_cbs"],
            fator_residuo_sistema_antigo=fator_icms_iss,
            custo_bruto=custo_bruto_novo,
            tributos_recuperaveis_compra=trib_recup,
            tributos_nao_recuperaveis_compra=trib_nao_recup,
            custo_efetivo_liquido=custo_liq_novo,
            base_calculo_is=base_is,
            valor_is=valor_is,
            base_calculo_ibs_cbs=base_ibscbs,
            aliq_cbs_efetiva=aliq_cbs_ef * 100.0,
            aliq_ibs_uf_efetiva=aliq_ibs_uf_ef * 100.0,
            aliq_ibs_mun_efetiva=aliq_ibs_mun_ef * 100.0,
            valor_cbs=valor_cbs,
            valor_ibs_uf=valor_ibs_uf,
            valor_ibs_mun=valor_ibs_mun,
            valor_tributos_residuais_antigos=valor_antigos_residuais,
            total_tributos_venda=total_tributos_venda,
            despesas_variaveis_reais=desp_var_nova,
            despesas_fixas_reais=desp_fixa,
            receita_liquida=receita_liquida_nova,
            novo_preco_venda=novo_preco,
            novo_lucro_liquido=novo_lucro,
            nova_margem_sobre_venda_pct=nova_margem_venda,
            nova_margem_sobre_rec_liq_pct=nova_margem_rec_liq,
            origem_parametros=origem,
            alertas_fiscais=alertas
        )

        # Comparativo
        diff_preco = res_novo.novo_preco_venda - res_atual.preco_venda
        var_preco_pct = (diff_preco / res_atual.preco_venda) * 100.0 if res_atual.preco_venda > 0 else 0.0
        diff_lucro = res_novo.novo_lucro_liquido - res_atual.lucro_liquido
        var_lucro_pct = (diff_lucro / abs(res_atual.lucro_liquido)) * 100.0 if res_atual.lucro_liquido != 0 else 0.0

        carga_liq_atual = res_atual.tributos_incidentes_venda - res_atual.creditos_tributarios_compra
        carga_liq_nova = res_novo.total_tributos_venda - res_novo.tributos_recuperaveis_compra
        diff_carga = carga_liq_nova - carga_liq_atual
        var_carga_pct = (diff_carga / abs(carga_liq_atual)) * 100.0 if carga_liq_atual != 0 else 0.0

        # Impacto financeiro líquido (positivo = ganho financeiro/redução de carga; negativo = perda/aumento de custo)
        impacto_financeiro = diff_lucro - (diff_preco if objetivo != ObjetivoPrecificacao.MANTER_PRECO_ATUAL else 0.0)

        comparativo = ResultadoComparativo(
            diferenca_preco_reais=diff_preco,
            variacao_preco_pct=var_preco_pct,
            diferenca_lucro_reais=diff_lucro,
            variacao_lucro_pct=var_lucro_pct,
            diferenca_carga_tributaria_reais=diff_carga,
            variacao_carga_tributaria_pct=var_carga_pct,
            impacto_financeiro_liquido=impacto_financeiro
        )

        return SimulacaoCompletaResult(
            produto=produto,
            objetivo=objetivo,
            atual=res_atual,
            novo=res_novo,
            comparativo=comparativo,
            memoria_calculo=memoria,
            versao_tabela=VERSAO_TABELA_TRIBUTARIA,
            data_atualizacao_parametros=DATA_ATUALIZACAO_PARAMETROS,
            fonte_motor=fonte_motor
        )
