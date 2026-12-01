import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from core.models import (
    ProdutoInput, CenarioAtualInput, ParametrosReformaInput,
    RegimeTributario, ModalidadeCredito, ObjetivoPrecificacao
)
from core.calculator_engine import MotorPrecificacaoRTC
from core.tax_tables import consultar_ncm_local, VERSAO_TABELA_TRIBUTARIA, DATA_ATUALIZACAO_PARAMETROS
from data.database import DatabaseManager
from reports.exporter import exportar_pdf_ou_html, imprimir_relatorio_navegador


class AppPrecificadorRTCPro:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Precificador & Margem Pro — Reforma Tributária (IBS / CBS / IS)")
        self.root.geometry("1220x780")
        self.root.configure(bg="#f1f5f9")

        self.motor = MotorPrecificacaoRTC()
        self.db = DatabaseManager()
        self.ultimo_resultado = None
        self.lista_produtos_comparacao = []

        self._configurar_estilos()
        self._construir_layout()
        self._verificar_status_api()
        self.executar_calculo()

    def _configurar_estilos(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#f1f5f9")
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=[12, 6])
        style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        style.configure("Title.TLabel", background="#0f172a", foreground="#ffffff", font=("Segoe UI", 13, "bold"))
        style.configure("SubTitle.TLabel", background="#0f172a", foreground="#94a3b8", font=("Segoe UI", 9))
        style.configure("Sec.TLabel", background="#ffffff", foreground="#1e3a8a", font=("Segoe UI", 10, "bold"))
        style.configure("Field.TLabel", background="#ffffff", foreground="#334155", font=("Segoe UI", 9))

    def _construir_layout(self):
        top = tk.Frame(self.root, bg="#0f172a", padx=18, pady=10)
        top.pack(fill="x")
        ttk.Label(top, text="Precificador & Análise de Rentabilidade — Reforma Tributária (LC 214/2025)", style="Title.TLabel").pack(anchor="w")
        self.lbl_meta_top = ttk.Label(
            top,
            text=f"Base: {VERSAO_TABELA_TRIBUTARIA} | Atualizado em: {DATA_ATUALIZACAO_PARAMETROS} | Status API RFB: Verificando...",
            style="SubTitle.TLabel"
        )
        self.lbl_meta_top.pack(anchor="w")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=10)

        self.tab_simulador = tk.Frame(self.notebook, bg="#f1f5f9")
        self.tab_comparativo = tk.Frame(self.notebook, bg="#f1f5f9")
        self.tab_memoria = tk.Frame(self.notebook, bg="#f1f5f9")
        self.tab_historico = tk.Frame(self.notebook, bg="#f1f5f9")

        self.notebook.add(self.tab_simulador, text="1. Simulador & Precificação")
        self.notebook.add(self.tab_comparativo, text="2. Multi-Produtos & Comparação")
        self.notebook.add(self.tab_memoria, text="3. Memória de Cálculo & Alertas")
        self.notebook.add(self.tab_historico, text="4. Histórico Salvo (SQLite)")

        self._montar_aba_simulador()
        self._montar_aba_comparativo()
        self._montar_aba_memoria()
        self._montar_aba_historico()

    def _verificar_status_api(self):
        status = self.motor.rfb_client.verificar_disponibilidade()
        txt_rr = "ONLINE (localhost:8080)" if status["regime_regular"] else "OFFLINE (Usando Motor Local LC 214/2025)"
        self.lbl_meta_top.config(
            text=f"Base: {VERSAO_TABELA_TRIBUTARIA} | Atualizado: {DATA_ATUALIZACAO_PARAMETROS} | API RFB: {txt_rr}"
        )

    def _montar_aba_simulador(self):
        paned = tk.PanedWindow(self.tab_simulador, orient="horizontal", bg="#f1f5f9", sashwidth=6)
        paned.pack(fill="both", expand=True)

        left_container = tk.Frame(paned, bg="#f1f5f9")
        right_container = tk.Frame(paned, bg="#f1f5f9")
        paned.add(left_container, width=620)
        paned.add(right_container, width=570)

        canvas = tk.Canvas(left_container, bg="#f1f5f9", highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_container, orient="vertical", command=canvas.yview)
        form_frame = tk.Frame(canvas, bg="#f1f5f9")
        form_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=form_frame, anchor="nw", width=595)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ETAPA 1
        c1 = ttk.Frame(form_frame, style="Card.TFrame", padding=10)
        c1.pack(fill="x", pady=(0, 8))
        ttk.Label(c1, text="ETAPA 1 — Identificação do Produto & Custo de Aquisição", style="Sec.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        ttk.Label(c1, text="Código:", style="Field.TLabel").grid(row=1, column=0, sticky="w")
        self.ent_cod = ttk.Entry(c1, width=14)
        self.ent_cod.insert(0, "PROD-001")
        self.ent_cod.grid(row=1, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c1, text="Descrição:", style="Field.TLabel").grid(row=1, column=2, sticky="w")
        self.ent_desc = ttk.Entry(c1, width=28)
        self.ent_desc.insert(0, "Produto Comercial Exemplo")
        self.ent_desc.grid(row=1, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c1, text="NCM:", style="Field.TLabel").grid(row=2, column=0, sticky="w")
        f_ncm = tk.Frame(c1, bg="#ffffff")
        f_ncm.grid(row=2, column=1, sticky="w", padx=4, pady=2)
        self.ent_ncm = ttk.Entry(f_ncm, width=11)
        self.ent_ncm.insert(0, "00000000")
        self.ent_ncm.pack(side="left")
        tk.Button(f_ncm, text="Buscar", command=self._buscar_ncm, font=("Segoe UI", 7), bg="#e2e8f0").pack(side="left", padx=2)

        ttk.Label(c1, text="NBS (Serviço):", style="Field.TLabel").grid(row=2, column=2, sticky="w")
        self.ent_nbs = ttk.Entry(c1, width=14)
        self.ent_nbs.grid(row=2, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c1, text="CST:", style="Field.TLabel").grid(row=3, column=0, sticky="w")
        self.ent_cst = ttk.Entry(c1, width=10)
        self.ent_cst.insert(0, "000")
        self.ent_cst.grid(row=3, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c1, text="cClassTrib:", style="Field.TLabel").grid(row=3, column=2, sticky="w")
        self.ent_cclasstrib = ttk.Entry(c1, width=14)
        self.ent_cclasstrib.insert(0, "000001")
        self.ent_cclasstrib.grid(row=3, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c1, text="UF Origem / Destino:", style="Field.TLabel").grid(row=4, column=0, sticky="w")
        f_uf = tk.Frame(c1, bg="#ffffff")
        f_uf.grid(row=4, column=1, sticky="w", padx=4, pady=2)
        self.ent_uf_orig = ttk.Entry(f_uf, width=5)
        self.ent_uf_orig.insert(0, "BA")
        self.ent_uf_orig.pack(side="left")
        ttk.Label(f_uf, text=" -> ", style="Field.TLabel").pack(side="left")
        self.ent_uf_dest = ttk.Entry(f_uf, width=5)
        self.ent_uf_dest.insert(0, "BA")
        self.ent_uf_dest.pack(side="left")

        ttk.Label(c1, text="Município IBGE:", style="Field.TLabel").grid(row=4, column=2, sticky="w")
        self.ent_ibge = ttk.Entry(c1, width=14)
        self.ent_ibge.insert(0, "2905701")
        self.ent_ibge.grid(row=4, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c1, text="Custo de Aquisição (R$):", style="Field.TLabel").grid(row=5, column=0, sticky="w")
        self.ent_custo = ttk.Entry(c1, width=14)
        self.ent_custo.insert(0, "100.00")
        self.ent_custo.grid(row=5, column=1, sticky="w", padx=4, pady=4)

        self.var_custo_com_imp = tk.BooleanVar(value=True)
        tk.Checkbutton(
            c1, text="Custo informado JÁ INCLUI tributos da nota",
            variable=self.var_custo_com_imp, bg="#ffffff", font=("Segoe UI", 8, "bold"), fg="#0f172a"
        ).grid(row=5, column=2, columnspan=2, sticky="w")

        # ETAPA 2
        c2 = ttk.Frame(form_frame, style="Card.TFrame", padding=10)
        c2.pack(fill="x", pady=(0, 8))
        ttk.Label(c2, text="ETAPA 2 — Cenário Atual (Sistema Vigente)", style="Sec.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        ttk.Label(c2, text="Preço Venda Atual (R$):", style="Field.TLabel").grid(row=1, column=0, sticky="w")
        self.ent_venda_atual = ttk.Entry(c2, width=14)
        self.ent_venda_atual.insert(0, "200.00")
        self.ent_venda_atual.grid(row=1, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c2, text="Tributos Venda Atual (%):", style="Field.TLabel").grid(row=1, column=2, sticky="w")
        self.ent_trib_atual = ttk.Entry(c2, width=12)
        self.ent_trib_atual.insert(0, "18.00")
        self.ent_trib_atual.grid(row=1, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c2, text="Crédito Compra Atual (%):", style="Field.TLabel").grid(row=2, column=0, sticky="w")
        self.ent_cred_atual = ttk.Entry(c2, width=14)
        self.ent_cred_atual.insert(0, "12.00")
        self.ent_cred_atual.grid(row=2, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c2, text="Desp. Variáveis (%):", style="Field.TLabel").grid(row=2, column=2, sticky="w")
        self.ent_desp_var = ttk.Entry(c2, width=12)
        self.ent_desp_var.insert(0, "0.00")
        self.ent_desp_var.grid(row=2, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c2, text="Desp. Fixas Unit. (R$):", style="Field.TLabel").grid(row=3, column=0, sticky="w")
        self.ent_desp_fixa = ttk.Entry(c2, width=14)
        self.ent_desp_fixa.insert(0, "0.00")
        self.ent_desp_fixa.grid(row=3, column=1, sticky="w", padx=4, pady=2)

        # ETAPA 3
        c3 = ttk.Frame(form_frame, style="Card.TFrame", padding=10)
        c3.pack(fill="x", pady=(0, 8))
        ttk.Label(c3, text="ETAPA 3 — Regime Tributário, Transição & Tributos (IBS / CBS / IS)", style="Sec.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        ttk.Label(c3, text="Ano da Simulação:", style="Field.TLabel").grid(row=1, column=0, sticky="w")
        self.cb_ano = ttk.Combobox(c3, values=[str(a) for a in range(2026, 2034)], state="readonly", width=10)
        self.cb_ano.set("2033")
        self.cb_ano.grid(row=1, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="Regime da Empresa:", style="Field.TLabel").grid(row=1, column=2, sticky="w")
        self.cb_regime_emp = ttk.Combobox(c3, values=[r.value for r in RegimeTributario], state="readonly", width=18)
        self.cb_regime_emp.set(RegimeTributario.LUCRO_REAL.value)
        self.cb_regime_emp.grid(row=1, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="Regime Fornecedor:", style="Field.TLabel").grid(row=2, column=0, sticky="w")
        self.cb_regime_forn = ttk.Combobox(c3, values=[r.value for r in RegimeTributario], state="readonly", width=16)
        self.cb_regime_forn.set(RegimeTributario.LUCRO_REAL.value)
        self.cb_regime_forn.grid(row=2, column=1, sticky="w", padx=4, pady=2)

        self.var_sn_fora = tk.BooleanVar(value=False)
        tk.Checkbutton(
            c3, text="Simples Nacional Híbrido (por fora)", variable=self.var_sn_fora, bg="#ffffff", font=("Segoe UI", 8)
        ).grid(row=2, column=2, columnspan=2, sticky="w")

        ttk.Label(c3, text="CBS Nominal (%):", style="Field.TLabel").grid(row=3, column=0, sticky="w")
        self.ent_cbs = ttk.Entry(c3, width=10)
        self.ent_cbs.insert(0, "8.80")
        self.ent_cbs.grid(row=3, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="IBS Estadual (%):", style="Field.TLabel").grid(row=3, column=2, sticky="w")
        self.ent_ibs_uf = ttk.Entry(c3, width=10)
        self.ent_ibs_uf.insert(0, "11.70")
        self.ent_ibs_uf.grid(row=3, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="IBS Municipal (%):", style="Field.TLabel").grid(row=4, column=0, sticky="w")
        self.ent_ibs_mun = ttk.Entry(c3, width=10)
        self.ent_ibs_mun.insert(0, "6.50")
        self.ent_ibs_mun.grid(row=4, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="DAS Simples (%):", style="Field.TLabel").grid(row=4, column=2, sticky="w")
        self.ent_das = ttk.Entry(c3, width=10)
        self.ent_das.insert(0, "6.00")
        self.ent_das.grid(row=4, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="Redução CBS (%):", style="Field.TLabel").grid(row=5, column=0, sticky="w")
        self.ent_red_cbs = ttk.Entry(c3, width=10)
        self.ent_red_cbs.insert(0, "0.00")
        self.ent_red_cbs.grid(row=5, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="Redução IBS (%):", style="Field.TLabel").grid(row=5, column=2, sticky="w")
        self.ent_red_ibs = ttk.Entry(c3, width=10)
        self.ent_red_ibs.insert(0, "0.00")
        self.ent_red_ibs.grid(row=5, column=3, sticky="w", padx=4, pady=2)

        self.var_sujeito_is = tk.BooleanVar(value=False)
        tk.Checkbutton(
            c3, text="Sujeito ao Imposto Seletivo (IS)", variable=self.var_sujeito_is, bg="#ffffff", font=("Segoe UI", 8, "bold"), fg="#b91c1c"
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=2)

        ttk.Label(c3, text="IS Ad Valorem (%):", style="Field.TLabel").grid(row=6, column=2, sticky="w")
        self.ent_is_pct = ttk.Entry(c3, width=10)
        self.ent_is_pct.insert(0, "0.00")
        self.ent_is_pct.grid(row=6, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="IS Específico (R$/un):", style="Field.TLabel").grid(row=7, column=0, sticky="w")
        self.ent_is_reais = ttk.Entry(c3, width=10)
        self.ent_is_reais.insert(0, "0.00")
        self.ent_is_reais.grid(row=7, column=1, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="IS na Compra (R$):", style="Field.TLabel").grid(row=7, column=2, sticky="w")
        self.ent_is_compra = ttk.Entry(c3, width=10)
        self.ent_is_compra.insert(0, "0.00")
        self.ent_is_compra.grid(row=7, column=3, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="Regra de Crédito:", style="Field.TLabel").grid(row=8, column=0, sticky="w")
        self.cb_credito = ttk.Combobox(c3, values=[m.value for m in ModalidadeCredito], state="readonly", width=34)
        self.cb_credito.set(ModalidadeCredito.CONFORME_OPERACAO.value)
        self.cb_credito.grid(row=8, column=1, columnspan=2, sticky="w", padx=4, pady=2)

        ttk.Label(c3, text="% Parcial:", style="Field.TLabel").grid(row=8, column=3, sticky="w")
        self.ent_cred_parcial = ttk.Entry(c3, width=7)
        self.ent_cred_parcial.insert(0, "100.0")
        self.ent_cred_parcial.grid(row=8, column=3, sticky="e", padx=4, pady=2)

        # ETAPA 4
        c4 = ttk.Frame(form_frame, style="Card.TFrame", padding=10)
        c4.pack(fill="x", pady=(0, 8))
        ttk.Label(c4, text="ETAPA 4 — Objetivo de Precificação", style="Sec.TLabel").pack(anchor="w", pady=(0, 4))
        self.cb_objetivo = ttk.Combobox(c4, values=[o.value for o in ObjetivoPrecificacao], state="readonly", width=55)
        self.cb_objetivo.set(ObjetivoPrecificacao.MANTER_LUCRO_REAIS.value)
        self.cb_objetivo.pack(fill="x", pady=2)

        btn_bar = tk.Frame(form_frame, bg="#f1f5f9")
        btn_bar.pack(fill="x", pady=6)
        tk.Button(
            btn_bar, text="CALCULAR PRECIFICAÇÃO", command=self.executar_calculo,
            bg="#1d4ed8", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=8, cursor="hand2"
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        tk.Button(
            btn_bar, text="+ Comparar Produto", command=self.adicionar_a_comparacao,
            bg="#0f766e", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=8, cursor="hand2"
        ).pack(side="left", padx=4)

        tk.Button(
            btn_bar, text="Salvar Histórico", command=self.salvar_no_banco,
            bg="#475569", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=8, cursor="hand2"
        ).pack(side="left", padx=(4, 0))

        # PAINEL DIREITO: ETAPA 5
        res_card = ttk.Frame(right_container, style="Card.TFrame", padding=12)
        res_card.pack(fill="both", expand=True)

        hdr_res = tk.Frame(res_card, bg="#ffffff")
        hdr_res.pack(fill="x")
        ttk.Label(hdr_res, text="ETAPA 5 — Painel Executivo de Resultados & Comparativo", style="Sec.TLabel").pack(side="left")

        tk.Button(hdr_res, text="Imprimir", command=self.imprimir_atual, bg="#e2e8f0", font=("Segoe UI", 8, "bold")).pack(side="right", padx=2)
        tk.Button(hdr_res, text="Exportar PDF", command=self.exportar_pdf_atual, bg="#dc2626", fg="white", font=("Segoe UI", 8, "bold")).pack(side="right", padx=2)

        self.txt_resumo = tk.Text(res_card, height=22, font=("Consolas", 10), bg="#f8fafc", fg="#0f172a", relief="flat", padx=10, pady=10)
        self.txt_resumo.pack(fill="x", pady=8)

        ttk.Label(res_card, text="Comparativo Visual (Cenário Atual vs. Novo Cenário):", style="Field.TLabel").pack(anchor="w")
        self.canvas_grafico = tk.Canvas(res_card, height=210, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1")
        self.canvas_grafico.pack(fill="both", expand=True, pady=(4, 0))

    def _buscar_ncm(self):
        ncm = self.ent_ncm.get().strip()
        info = consultar_ncm_local(ncm)
        if info:
            self.ent_desc.delete(0, tk.END)
            self.ent_desc.insert(0, info["descricao"])
            self.ent_cst.delete(0, tk.END)
            self.ent_cst.insert(0, info["cst"])
            self.ent_cclasstrib.delete(0, tk.END)
            self.ent_cclasstrib.insert(0, info["c_class_trib"])
            self.var_sujeito_is.set(info["sujeito_is"])
            self.ent_is_pct.delete(0, tk.END)
            self.ent_is_pct.insert(0, f"{info['aliq_is_default']:.2f}")
            messagebox.showinfo("NCM Encontrado", f"Parâmetros aplicados para NCM {ncm}:\n{info['descricao']}")
        else:
            messagebox.showinfo("NCM Não Mapeado Localmente", "NCM não encontrado na tabela resumida local. Informe CST/cClassTrib ou conecte a API Java da RFB.")

    def _parse(self, entry_widget) -> float:
        return float(entry_widget.get().replace(",", ".").strip() or "0")

    def _fmt(self, v: float) -> str:
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _coletar_inputs(self):
        prod = ProdutoInput(
            codigo=self.ent_cod.get().strip() or "PROD-001",
            descricao=self.ent_desc.get().strip() or "Produto",
            ncm=self.ent_ncm.get().strip(),
            nbs=self.ent_nbs.get().strip(),
            cst=self.ent_cst.get().strip() or "000",
            c_class_trib=self.ent_cclasstrib.get().strip() or "000001",
            uf_origem=self.ent_uf_orig.get().strip() or "BA",
            uf_destino=self.ent_uf_dest.get().strip() or "BA",
            municipio_ibge=self.ent_ibge.get().strip() or "2905701"
        )
        atual = CenarioAtualInput(
            preco_venda_atual=self._parse(self.ent_venda_atual),
            custo_aquisicao_bruto=self._parse(self.ent_custo),
            custo_inclui_tributos=self.var_custo_com_imp.get(),
            aliquota_tributos_venda_pct=self._parse(self.ent_trib_atual),
            aliquota_credito_compra_pct=self._parse(self.ent_cred_atual),
            despesas_variaveis_pct=self._parse(self.ent_desp_var),
            despesas_fixas_rateio_reais=self._parse(self.ent_desp_fixa)
        )
        reforma = ParametrosReformaInput(
            ano_simulacao=int(self.cb_ano.get()),
            regime_empresa=RegimeTributario(self.cb_regime_emp.get()),
            regime_fornecedor=RegimeTributario(self.cb_regime_forn.get()),
            simples_recolhe_por_fora=self.var_sn_fora.get(),
            simples_das_aliquota_efetiva_pct=self._parse(self.ent_das),
            aliq_cbs_nominal=self._parse(self.ent_cbs),
            aliq_ibs_uf_nominal=self._parse(self.ent_ibs_uf),
            aliq_ibs_mun_nominal=self._parse(self.ent_ibs_mun),
            reducao_cbs_pct=self._parse(self.ent_red_cbs),
            reducao_ibs_pct=self._parse(self.ent_red_ibs),
            sujeito_is=self.var_sujeito_is.get(),
            aliq_is_ad_valorem=self._parse(self.ent_is_pct),
            valor_is_especifico=self._parse(self.ent_is_reais),
            modalidade_credito=ModalidadeCredito(self.cb_credito.get()),
            percentual_credito_parcial=self._parse(self.ent_cred_parcial),
            is_embutido_compra_nao_recuperavel=self._parse(self.ent_is_compra)
        )
        objetivo = ObjetivoPrecificacao(self.cb_objetivo.get())
        return prod, atual, reforma, objetivo

    def executar_calculo(self):
        try:
            prod, atual, reforma, objetivo = self._coletar_inputs()
            res = self.motor.simular(prod, atual, reforma, objetivo, tentar_api_rfb=False)
            self.ultimo_resultado = res
            self._renderizar_resultados(res)
            self._desenhar_grafico(res)
        except Exception as e:
            messagebox.showerror("Erro de Cálculo", str(e))

    def _renderizar_resultados(self, res):
        self.txt_resumo.delete("1.0", tk.END)
        linhas = [
            f"CENÁRIO ATUAL ({res.produto.codigo} — {res.produto.descricao})",
            f"  Preço de Venda Atual:       {self._fmt(res.atual.preco_venda)}",
            f"  Custo Bruto / Efetivo Líq.: {self._fmt(res.atual.custo_bruto)} / {self._fmt(res.atual.custo_efetivo_liquido)}",
            f"  Créditos na Compra:         {self._fmt(res.atual.creditos_tributarios_compra)}",
            f"  Tributos na Venda:          {self._fmt(res.atual.tributos_incidentes_venda)}",
            f"  Lucro Líquido / Margem:     {self._fmt(res.atual.lucro_liquido)} ({res.atual.margem_lucro_sobre_rec_liq_pct:.2f}% s/ Rec. Líq.)",
            "-" * 66,
            f"NOVO CENÁRIO TRIBUTÁRIO — ANO {res.novo.ano_simulacao} [{res.novo.origem_parametros.value}]",
            f"  Custo Efetivo pós-Créditos: {self._fmt(res.novo.custo_efetivo_liquido)} (Recup: {self._fmt(res.novo.tributos_recuperaveis_compra)} | Não Recup: {self._fmt(res.novo.tributos_nao_recuperaveis_compra)})",
            f"  CBS ({res.novo.aliq_cbs_efetiva:.2f}%):               {self._fmt(res.novo.valor_cbs)}",
            f"  IBS Estadual ({res.novo.aliq_ibs_uf_efetiva:.2f}%):     {self._fmt(res.novo.valor_ibs_uf)}",
            f"  IBS Municipal ({res.novo.aliq_ibs_mun_efetiva:.2f}%):    {self._fmt(res.novo.valor_ibs_mun)}",
            f"  Imposto Seletivo (IS):      {self._fmt(res.novo.valor_is)} (Base IBS/CBS: {self._fmt(res.novo.base_calculo_ibs_cbs)})",
            f"  Tributos Antigos / DAS:     {self._fmt(res.novo.valor_tributos_residuais_antigos)}",
            f"  Total de Tributos Venda:    {self._fmt(res.novo.total_tributos_venda)}",
            f"  Receita Líquida:            {self._fmt(res.novo.receita_liquida)}",
            f"  NOVO PREÇO DE VENDA:        {self._fmt(res.novo.novo_preco_venda)}",
            f"  NOVO LUCRO LÍQUIDO:         {self._fmt(res.novo.novo_lucro_liquido)} ({res.novo.nova_margem_sobre_rec_liq_pct:.2f}% s/ Rec. Líq.)",
            "-" * 66,
            "COMPARATIVO E IMPACTO FINANCEIRO",
            f"  Diferença no Preço:         {self._fmt(res.comparativo.diferenca_preco_reais)} ({res.comparativo.variacao_preco_pct:+.2f}%)",
            f"  Diferença no Lucro:         {self._fmt(res.comparativo.diferenca_lucro_reais)} ({res.comparativo.variacao_lucro_pct:+.2f}%)",
            f"  Variação Carga Tributária:  {self._fmt(res.comparativo.diferenca_carga_tributaria_reais)} ({res.comparativo.variacao_carga_tributaria_pct:+.2f}%)"
        ]
        self.txt_resumo.insert("1.0", "\n".join(linhas))

        self.txt_memoria.delete("1.0", tk.END)
        texto_mem = "\n".join(res.memoria_calculo)
        if res.novo.alertas_fiscais:
            texto_mem += "\n\n=== ALERTAS E TRAVAS LEGAIS APLICADAS ===\n" + "\n".join(f"* {a}" for a in res.novo.alertas_fiscais)
        self.txt_memoria.insert("1.0", texto_mem)

    def _desenhar_grafico(self, res):
        c = self.canvas_grafico
        c.delete("all")
        w = c.winfo_width() or 520
        h = c.winfo_height() or 200

        categorias = [
            ("Preço Venda", res.atual.preco_venda, res.novo.novo_preco_venda),
            ("Custo Líquido", res.atual.custo_efetivo_liquido, res.novo.custo_efetivo_liquido),
            ("Tributos Venda", res.atual.tributos_incidentes_venda, res.novo.total_tributos_venda),
            ("Lucro Líquido", max(0, res.atual.lucro_liquido), max(0, res.novo.novo_lucro_liquido))
        ]
        max_val = max([max(a, b) for _, a, b in categorias] + [1.0])
        bar_area_h = h - 55
        col_w = w // len(categorias)

        c.create_rectangle(15, 8, 27, 18, fill="#64748b", outline="")
        c.create_text(32, 13, text="Cenário Atual", anchor="w", font=("Segoe UI", 8))
        c.create_rectangle(125, 8, 137, 18, fill="#2563eb", outline="")
        c.create_text(142, 13, text=f"Novo ({res.novo.ano_simulacao})", anchor="w", font=("Segoe UI", 8))

        for i, (nome, v_atual, v_novo) in enumerate(categorias):
            cx = i * col_w + col_w // 2
            h_atual = int((v_atual / max_val) * (bar_area_h - 20))
            h_novo = int((v_novo / max_val) * (bar_area_h - 20))
            y_base = h - 25

            c.create_rectangle(cx - 28, y_base - h_atual, cx - 3, y_base, fill="#64748b", outline="")
            c.create_text(cx - 15, y_base - h_atual - 8, text=f"{v_atual:.0f}", font=("Segoe UI", 8))

            c.create_rectangle(cx + 3, y_base - h_novo, cx + 28, y_base, fill="#2563eb", outline="")
            c.create_text(cx + 15, y_base - h_novo - 8, text=f"{v_novo:.0f}", font=("Segoe UI", 8, "bold"), fill="#1d4ed8")

            c.create_text(cx, h - 12, text=nome, font=("Segoe UI", 8, "bold"))

    def _montar_aba_comparativo(self):
        top_b = tk.Frame(self.tab_comparativo, bg="#f1f5f9", pady=6)
        top_b.pack(fill="x")
        tk.Button(top_b, text="Exportar Comparativo em PDF", command=self.exportar_pdf_comparativo, bg="#dc2626", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)
        tk.Button(top_b, text="Limpar Lista", command=self.limpar_comparacao, bg="#64748b", fg="white", font=("Segoe UI", 9)).pack(side="left", padx=4)

        cols = ("codigo", "descricao", "ncm", "ano", "preco_atual", "novo_preco", "var_pct", "lucro_atual", "novo_lucro", "trib_novo")
        self.tree_comp = ttk.Treeview(self.tab_comparativo, columns=cols, show="headings", height=20)
        headers = {
            "codigo": "Código", "descricao": "Produto", "ncm": "NCM", "ano": "Ano",
            "preco_atual": "Preço Atual", "novo_preco": "Novo Preço", "var_pct": "Var. %",
            "lucro_atual": "Lucro Atual", "novo_lucro": "Novo Lucro", "trib_novo": "Tributos Novos"
        }
        for k, v in headers.items():
            self.tree_comp.heading(k, text=v)
            self.tree_comp.column(k, width=105, anchor="center")
        self.tree_comp.column("descricao", width=210, anchor="w")
        self.tree_comp.pack(fill="both", expand=True)

    def adicionar_a_comparacao(self):
        if not self.ultimo_resultado:
            self.executar_calculo()
        res = self.ultimo_resultado
        self.lista_produtos_comparacao.append(res)
        self.tree_comp.insert("", tk.END, values=(
            res.produto.codigo, res.produto.descricao, res.produto.ncm, res.novo.ano_simulacao,
            self._fmt(res.atual.preco_venda), self._fmt(res.novo.novo_preco_venda),
            f"{res.comparativo.variacao_preco_pct:+.2f}%",
            self._fmt(res.atual.lucro_liquido), self._fmt(res.novo.novo_lucro_liquido),
            self._fmt(res.novo.total_tributos_venda)
        ))
        messagebox.showinfo("Adicionado", f"Produto '{res.produto.descricao}' adicionado à aba Multi-Produtos & Comparação.")

    def limpar_comparacao(self):
        self.lista_produtos_comparacao.clear()
        for item in self.tree_comp.get_children():
            self.tree_comp.delete(item)

    def _montar_aba_memoria(self):
        self.txt_memoria = tk.Text(self.tab_memoria, font=("Consolas", 10), bg="#ffffff", fg="#0f172a", padx=14, pady=14)
        self.txt_memoria.pack(fill="both", expand=True)

    def _montar_aba_historico(self):
        bar = tk.Frame(self.tab_historico, bg="#f1f5f9", pady=6)
        bar.pack(fill="x")
        tk.Button(bar, text="Atualizar Lista", command=self.carregar_historico, bg="#1d4ed8", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)

        cols = ("id", "data", "produto", "ncm", "ano", "regime", "preco_atual", "novo_preco", "var_pct", "novo_lucro")
        self.tree_hist = ttk.Treeview(self.tab_historico, columns=cols, show="headings", height=20)
        titles = {
            "id": "ID", "data": "Data/Hora", "produto": "Produto", "ncm": "NCM", "ano": "Ano",
            "regime": "Regime", "preco_atual": "Preço Atual", "novo_preco": "Novo Preço",
            "var_pct": "Var. %", "novo_lucro": "Novo Lucro"
        }
        for k, v in titles.items():
            self.tree_hist.heading(k, text=v)
            self.tree_hist.column(k, width=105, anchor="center")
        self.tree_hist.column("id", width=45)
        self.tree_hist.column("produto", width=200, anchor="w")
        self.tree_hist.pack(fill="both", expand=True)
        self.carregar_historico()

    def salvar_no_banco(self):
        if not self.ultimo_resultado:
            self.executar_calculo()
        res = self.ultimo_resultado
        inp = {"regime_empresa": self.cb_regime_emp.get(), "ano": res.novo.ano_simulacao}
        sim_id = self.db.salvar_simulacao(res, inp)
        self.carregar_historico()
        messagebox.showinfo("Salvo", f"Simulação #{sim_id} gravada no banco SQLite local.")

    def carregar_historico(self):
        for item in self.tree_hist.get_children():
            self.tree_hist.delete(item)
        for row in self.db.listar_historico():
            self.tree_hist.insert("", tk.END, values=(
                row["id"], row["data_hora"], f"{row['codigo_produto']} - {row['descricao_produto']}",
                row["ncm"], row["ano_simulacao"], row["regime_empresa"],
                self._fmt(row["preco_atual"]), self._fmt(row["novo_preco"]),
                f"{row['variacao_preco_pct']:+.2f}%", self._fmt(row["novo_lucro"])
            ))

    def exportar_pdf_atual(self):
        if not self.ultimo_resultado:
            self.executar_calculo()
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf"), ("HTML", "*.html")])
        if path:
            exportar_pdf_ou_html([self.ultimo_resultado], path)
            messagebox.showinfo("Exportado", f"Relatório salvo em:\n{path}")

    def exportar_pdf_comparativo(self):
        if not self.lista_produtos_comparacao:
            messagebox.showwarning("Lista Vazia", "Adicione produtos usando '+ Comparar Produto' primeiro.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf"), ("HTML", "*.html")])
        if path:
            exportar_pdf_ou_html(self.lista_produtos_comparacao, path)
            messagebox.showinfo("Exportado", f"Relatório comparativo salvo em:\n{path}")

    def imprimir_atual(self):
        if not self.ultimo_resultado:
            self.executar_calculo()
        imprimir_relatorio_navegador([self.ultimo_resultado])
