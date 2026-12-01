import unittest
import os
import tempfile
from core.models import (
    ProdutoInput, CenarioAtualInput, ParametrosReformaInput,
    RegimeTributario, ModalidadeCredito, ObjetivoPrecificacao
)
from core.calculator_engine import MotorPrecificacaoRTC
from reports.exporter import exportar_pdf_ou_html


class TestPrecificadorRTC(unittest.TestCase):
    def setUp(self):
        self.motor = MotorPrecificacaoRTC()
        self.prod_padrao = ProdutoInput(codigo="P1", descricao="Produto Teste", ncm="00000000", cst="000", c_class_trib="000001")
        self.atual_padrao = CenarioAtualInput(
            preco_venda_atual=200.00,
            custo_aquisicao_bruto=100.00,
            custo_inclui_tributos=True,
            aliquota_tributos_venda_pct=18.0,
            aliquota_credito_compra_pct=12.0
        )

    def test_01_credito_integral_manter_lucro_reais_2033(self):
        ref = ParametrosReformaInput(
            ano_simulacao=2033,
            regime_empresa=RegimeTributario.LUCRO_REAL,
            aliq_cbs_nominal=8.80, aliq_ibs_uf_nominal=11.70, aliq_ibs_mun_nominal=6.50,
            modalidade_credito=ModalidadeCredito.INTEGRAL
        )
        res = self.motor.simular(self.prod_padrao, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_LUCRO_REAIS, False)
        self.assertAlmostEqual(res.atual.lucro_liquido, 76.00, places=2)
        self.assertAlmostEqual(res.novo.novo_lucro_liquido, 76.00, places=2)
        self.assertAlmostEqual(res.novo.novo_preco_venda, 196.52, places=2)

    def test_02_credito_parcial_50_pct(self):
        ref = ParametrosReformaInput(
            ano_simulacao=2033,
            regime_empresa=RegimeTributario.LUCRO_REAL,
            aliq_cbs_nominal=8.80, aliq_ibs_uf_nominal=11.70, aliq_ibs_mun_nominal=6.50,
            modalidade_credito=ModalidadeCredito.PARCIAL,
            percentual_credito_parcial=50.0
        )
        res = self.motor.simular(self.prod_padrao, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_LUCRO_REAIS, False)
        self.assertAlmostEqual(res.novo.tributos_recuperaveis_compra, 10.63, places=2)
        self.assertAlmostEqual(res.novo.novo_lucro_liquido, 76.00, places=2)

    def test_03_sem_direito_credito_manter_margem_pct(self):
        ref = ParametrosReformaInput(
            ano_simulacao=2033,
            regime_empresa=RegimeTributario.LUCRO_PRESUMIDO,
            aliq_cbs_nominal=8.80, aliq_ibs_uf_nominal=11.70, aliq_ibs_mun_nominal=6.50,
            modalidade_credito=ModalidadeCredito.SEM_CREDITO
        )
        res = self.motor.simular(self.prod_padrao, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_MARGEM_PCT, False)
        self.assertAlmostEqual(res.novo.nova_margem_sobre_rec_liq_pct, res.atual.margem_lucro_sobre_rec_liq_pct, places=2)
        self.assertGreater(res.novo.novo_preco_venda, 200.00)

    def test_04_simples_nacional_bloqueio_credito_entrada(self):
        ref = ParametrosReformaInput(
            ano_simulacao=2033,
            regime_empresa=RegimeTributario.SIMPLES_NACIONAL,
            simples_recolhe_por_fora=False,
            simples_das_aliquota_efetiva_pct=8.0,
            modalidade_credito=ModalidadeCredito.INTEGRAL
        )
        res = self.motor.simular(self.prod_padrao, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_PRECO_ATUAL, False)
        self.assertEqual(res.novo.tributos_recuperaveis_compra, 0.0)
        self.assertTrue(any("BLOQUEIO LEGAL" in a for a in res.novo.alertas_fiscais))

    def test_05_cesta_basica_reducao_100_pct(self):
        prod_arroz = ProdutoInput(codigo="ARZ", descricao="Arroz", ncm="10063021", cst="200", c_class_trib="200003")
        ref = ParametrosReformaInput(ano_simulacao=2033, regime_empresa=RegimeTributario.LUCRO_REAL)
        res = self.motor.simular(prod_arroz, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_LUCRO_REAIS, False)
        self.assertEqual(res.novo.aliq_cbs_efetiva, 0.0)
        self.assertEqual(res.novo.aliq_ibs_uf_efetiva, 0.0)
        self.assertEqual(res.novo.aliq_ibs_mun_efetiva, 0.0)

    def test_06_imposto_seletivo_cascata_base_ibscbs(self):
        prod_cerveja = ProdutoInput(codigo="CRV", descricao="Cerveja", ncm="22030000", cst="000", c_class_trib="000010")
        ref = ParametrosReformaInput(
            ano_simulacao=2033,
            regime_empresa=RegimeTributario.LUCRO_REAL,
            sujeito_is=True,
            aliq_is_ad_valorem=10.0,
            aliq_cbs_nominal=8.80, aliq_ibs_uf_nominal=0.05, aliq_ibs_mun_nominal=0.05
        )
        res = self.motor.simular(prod_cerveja, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_PRECO_ATUAL, False)
        self.assertAlmostEqual(res.novo.base_calculo_ibs_cbs, res.novo.base_calculo_is + res.novo.valor_is, places=4)

    def test_07_custo_informado_sem_impostos_evita_duplicidade(self):
        atual_sem_imp = CenarioAtualInput(preco_venda_atual=200.0, custo_aquisicao_bruto=88.0, custo_inclui_tributos=False)
        ref = ParametrosReformaInput(ano_simulacao=2033, regime_empresa=RegimeTributario.LUCRO_REAL)
        res = self.motor.simular(self.prod_padrao, atual_sem_imp, ref, ObjetivoPrecificacao.MANTER_LUCRO_REAIS, False)
        self.assertEqual(res.novo.custo_efetivo_liquido, 88.0)
        self.assertEqual(res.novo.tributos_recuperaveis_compra, 0.0)

    def test_08_transicao_2026_teste_vs_2027_cbs_cheia(self):
        ref_2026 = ParametrosReformaInput(ano_simulacao=2026, regime_empresa=RegimeTributario.LUCRO_REAL)
        res_2026 = self.motor.simular(self.prod_padrao, self.atual_padrao, ref_2026, ObjetivoPrecificacao.MANTER_PRECO_ATUAL, False)
        self.assertAlmostEqual(res_2026.novo.aliq_cbs_efetiva, 0.90, places=2)
        self.assertAlmostEqual(res_2026.novo.aliq_ibs_uf_efetiva + res_2026.novo.aliq_ibs_mun_efetiva, 0.10, places=2)

        ref_2027 = ParametrosReformaInput(ano_simulacao=2027, regime_empresa=RegimeTributario.LUCRO_REAL)
        res_2027 = self.motor.simular(self.prod_padrao, self.atual_padrao, ref_2027, ObjetivoPrecificacao.MANTER_PRECO_ATUAL, False)
        self.assertAlmostEqual(res_2027.novo.aliq_cbs_efetiva, 8.80, places=2)
        self.assertAlmostEqual(res_2027.novo.aliq_ibs_uf_efetiva + res_2027.novo.aliq_ibs_mun_efetiva, 0.10, places=2)

    def test_09_exportacao_pdf_nativa(self):
        ref = ParametrosReformaInput(ano_simulacao=2033, regime_empresa=RegimeTributario.LUCRO_REAL)
        res = self.motor.simular(self.prod_padrao, self.atual_padrao, ref, ObjetivoPrecificacao.MANTER_LUCRO_REAIS, False)
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            pdf_path = tmp.name
        try:
            exportar_pdf_ou_html([res], pdf_path)
            self.assertTrue(os.path.exists(pdf_path))
            self.assertGreater(os.path.getsize(pdf_path), 500)
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
