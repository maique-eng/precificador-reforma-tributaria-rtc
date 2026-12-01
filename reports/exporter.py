import os
import webbrowser
from datetime import datetime
from typing import List
from core.models import SimulacaoCompletaResult

def _fmt_brl(val: float) -> str:
    return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def gerar_html_relatorio(resultados: List[SimulacaoCompletaResult], titulo: str = "Relatório de Precificação — Reforma Tributária (IBS/CBS/IS)") -> str:
    data_emissao = datetime.now().strftime("%d/%m/%Y %H:%M")
    versao_tab = resultados[0].versao_tabela if resultados else "LC 214/2025"
    data_att = resultados[0].data_atualizacao_parametros if resultados else "2026-12-01"

    blocos_html = []
    for idx, res in enumerate(resultados, 1):
        alertas_html = ""
        if res.novo.alertas_fiscais:
            itens_alerta = "".join(f"<li>{a}</li>" for a in res.novo.alertas_fiscais)
            alertas_html = f"""
            <div class="alert-box">
                <strong>Observações e Regras Legais Aplicadas:</strong>
                <ul>{itens_alerta}</ul>
            </div>
            """

        memoria_html = "<br>".join(res.memoria_calculo)

        blocos_html.append(f"""
        <div class="card">
            <h2>{idx}. {res.produto.codigo} — {res.produto.descricao}</h2>
            <p class="meta">
                <strong>NCM:</strong> {res.produto.ncm or '-'} |
                <strong>NBS:</strong> {res.produto.nbs or '-'} |
                <strong>CST / cClassTrib:</strong> {res.produto.cst} / {res.produto.c_class_trib} |
                <strong>Operação:</strong> {res.produto.uf_origem} &rarr; {res.produto.uf_destino} (IBGE {res.produto.municipio_ibge}) |
                <strong>Ano Simulado:</strong> {res.novo.ano_simulacao}
            </p>
            <p class="meta">
                <strong>Objetivo:</strong> {res.objetivo.value} |
                <strong>Origem dos Parâmetros:</strong> {res.novo.origem_parametros.value} |
                <strong>Motor:</strong> {res.fonte_motor}
            </p>

            <table>
                <thead>
                    <tr>
                        <th>Indicador</th>
                        <th>Cenário Atual</th>
                        <th>Novo Cenário ({res.novo.ano_simulacao})</th>
                        <th>Variação / Impacto</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><strong>Preço de Venda Final</strong></td>
                        <td>{_fmt_brl(res.atual.preco_venda)}</td>
                        <td><strong>{_fmt_brl(res.novo.novo_preco_venda)}</strong></td>
                        <td>{_fmt_brl(res.comparativo.diferenca_preco_reais)} ({res.comparativo.variacao_preco_pct:+.2f}%)</td>
                    </tr>
                    <tr>
                        <td>Custo de Aquisição Bruto</td>
                        <td>{_fmt_brl(res.atual.custo_bruto)}</td>
                        <td>{_fmt_brl(res.novo.custo_bruto)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td>(-) Créditos Tributários Recuperáveis</td>
                        <td>{_fmt_brl(res.atual.creditos_tributarios_compra)}</td>
                        <td>{_fmt_brl(res.novo.tributos_recuperaveis_compra)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td>(+) Tributos Não Recuperáveis na Compra</td>
                        <td>{_fmt_brl(res.atual.tributos_nao_recuperaveis_compra)}</td>
                        <td>{_fmt_brl(res.novo.tributos_nao_recuperaveis_compra)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td><strong>Custo Efetivo Líquido</strong></td>
                        <td>{_fmt_brl(res.atual.custo_efetivo_liquido)}</td>
                        <td>{_fmt_brl(res.novo.custo_efetivo_liquido)}</td>
                        <td>{_fmt_brl(res.novo.custo_efetivo_liquido - res.atual.custo_efetivo_liquido)}</td>
                    </tr>
                    <tr>
                        <td>CBS ({res.novo.aliq_cbs_efetiva:.2f}%)</td>
                        <td>—</td>
                        <td>{_fmt_brl(res.novo.valor_cbs)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td>IBS Estadual ({res.novo.aliq_ibs_uf_efetiva:.2f}%)</td>
                        <td>—</td>
                        <td>{_fmt_brl(res.novo.valor_ibs_uf)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td>IBS Municipal ({res.novo.aliq_ibs_mun_efetiva:.2f}%)</td>
                        <td>—</td>
                        <td>{_fmt_brl(res.novo.valor_ibs_mun)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td>Imposto Seletivo (IS)</td>
                        <td>—</td>
                        <td>{_fmt_brl(res.novo.valor_is)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td>Tributos Antigos / Residuais / DAS</td>
                        <td>{_fmt_brl(res.atual.tributos_incidentes_venda)}</td>
                        <td>{_fmt_brl(res.novo.valor_tributos_residuais_antigos)}</td>
                        <td>—</td>
                    </tr>
                    <tr>
                        <td><strong>Total de Tributos na Venda</strong></td>
                        <td>{_fmt_brl(res.atual.tributos_incidentes_venda)}</td>
                        <td>{_fmt_brl(res.novo.total_tributos_venda)}</td>
                        <td>{_fmt_brl(res.comparativo.diferenca_carga_tributaria_reais)} ({res.comparativo.variacao_carga_tributaria_pct:+.2f}%)</td>
                    </tr>
                    <tr>
                        <td>Receita Líquida (sem tributos)</td>
                        <td>{_fmt_brl(res.atual.receita_liquida)}</td>
                        <td>{_fmt_brl(res.novo.receita_liquida)}</td>
                        <td>{_fmt_brl(res.novo.receita_liquida - res.atual.receita_liquida)}</td>
                    </tr>
                    <tr>
                        <td><strong>Lucro Líquido Unitário</strong></td>
                        <td>{_fmt_brl(res.atual.lucro_liquido)}</td>
                        <td><strong>{_fmt_brl(res.novo.novo_lucro_liquido)}</strong></td>
                        <td>{_fmt_brl(res.comparativo.diferenca_lucro_reais)} ({res.comparativo.variacao_lucro_pct:+.2f}%)</td>
                    </tr>
                    <tr>
                        <td>Margem Líquida (% sobre Receita Líquida)</td>
                        <td>{res.atual.margem_lucro_sobre_rec_liq_pct:.2f}%</td>
                        <td>{res.novo.nova_margem_sobre_rec_liq_pct:.2f}%</td>
                        <td>{res.novo.nova_margem_sobre_rec_liq_pct - res.atual.margem_lucro_sobre_rec_liq_pct:+.2f} p.p.</td>
                    </tr>
                </tbody>
            </table>

            {alertas_html}

            <div class="memoria">
                <strong>Memória Detalhada de Cálculo:</strong><br>
                {memoria_html}
            </div>
        </div>
        """)

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>{titulo}</title>
<style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1e293b; margin: 24px; background: #fff; }}
    .header {{ border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 20px; }}
    .header h1 {{ margin: 0; font-size: 20px; color: #0f172a; }}
    .header p {{ margin: 4px 0 0; font-size: 12px; color: #475569; }}
    .card {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 16px; margin-bottom: 24px; page-break-inside: avoid; }}
    .card h2 {{ margin: 0 0 8px; font-size: 16px; color: #1d4ed8; }}
    .meta {{ font-size: 12px; color: #334155; margin: 4px 0; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 12px; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 6px 8px; text-align: right; }}
    th:first-child, td:first-child {{ text-align: left; }}
    th {{ background: #f1f5f9; color: #0f172a; }}
    .alert-box {{ background: #fef3c7; border-left: 4px solid #d97706; padding: 8px 12px; margin-top: 12px; font-size: 11.5px; }}
    .alert-box ul {{ margin: 4px 0 0 16px; padding: 0; }}
    .memoria {{ background: #f8fafc; border: 1px solid #e2e8f0; padding: 10px; margin-top: 12px; font-size: 11px; line-height: 1.45; font-family: Consolas, monospace; }}
    .disclaimer {{ font-size: 11px; color: #64748b; border-top: 1px solid #cbd5e1; padding-top: 10px; margin-top: 20px; }}
    @media print {{
        body {{ margin: 10px; }}
        .no-print {{ display: none; }}
    }}
</style>
</head>
<body>
    <div class="header">
        <h1>{titulo}</h1>
        <p>Emitido em: {data_emissao} | Referência Normativa: {versao_tab} (Atualizado em {data_att})</p>
    </div>
    {''.join(blocos_html)}
    <div class="disclaimer">
        Nota Técnica: Ferramenta de apoio gerencial para simulação de formação de preços e margens com base na LC 214/2025 e arquitetura dos repositórios abertos da Receita Federal do Brasil. Não substitui a apuração fiscal oficial nem constitui software homologado pela RFB.
    </div>
</body>
</html>
"""
    return html

def exportar_pdf_ou_html(resultados: List[SimulacaoCompletaResult], caminho_saida: str) -> str:
    """
    Gera PDF nativo usando reportlab/fpdf2 se instalado, ou gera um PDF minimalista puro em Python (sem dependências externas)
    garantindo que a exportação em .pdf funcione imediatamente em qualquer máquina Windows.
    """
    if caminho_saida.lower().endswith(".html"):
        html = gerar_html_relatorio(resultados)
        with open(caminho_saida, "w", encoding="utf-8") as f:
            f.write(html)
        return caminho_saida

    # Tenta reportlab primeiro se disponível
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        c = canvas.Canvas(caminho_saida, pagesize=A4)
        width, height = A4
        y = height - 40
        c.setFont("Helvetica-Bold", 13)
        c.drawString(40, y, "Relatorio de Precificacao — Reforma Tributaria (IBS/CBS/IS)")
        y -= 18
        c.setFont("Helvetica", 9)
        c.drawString(40, y, f"Emissao: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Ref: LC 214/2025")
        y -= 24

        for res in resultados:
            if y < 180:
                c.showPage()
                y = height - 40
            c.setFont("Helvetica-Bold", 11)
            c.drawString(40, y, f"Produto: {res.produto.codigo} - {res.produto.descricao} (NCM: {res.produto.ncm}) | Ano: {res.novo.ano_simulacao}")
            y -= 15
            c.setFont("Helvetica", 9)
            linhas = [
                f"Objetivo: {res.objetivo.value}",
                f"Cenario Atual -> Preco: {_fmt_brl(res.atual.preco_venda)} | Custo Liq: {_fmt_brl(res.atual.custo_efetivo_liquido)} | Trib Venda: {_fmt_brl(res.atual.tributos_incidentes_venda)} | Lucro: {_fmt_brl(res.atual.lucro_liquido)} ({res.atual.margem_lucro_sobre_rec_liq_pct:.2f}%)",
                f"Novo Cenario  -> Preco: {_fmt_brl(res.novo.novo_preco_venda)} | Custo Liq: {_fmt_brl(res.novo.custo_efetivo_liquido)} | Lucro: {_fmt_brl(res.novo.novo_lucro_liquido)} ({res.novo.nova_margem_sobre_rec_liq_pct:.2f}%)",
                f"Detalhamento Tributos -> CBS: {_fmt_brl(res.novo.valor_cbs)} | IBS UF: {_fmt_brl(res.novo.valor_ibs_uf)} | IBS Mun: {_fmt_brl(res.novo.valor_ibs_mun)} | IS: {_fmt_brl(res.novo.valor_is)} | Residuais: {_fmt_brl(res.novo.valor_tributos_residuais_antigos)}",
                f"Comparativo   -> Var. Preco: {_fmt_brl(res.comparativo.diferenca_preco_reais)} ({res.comparativo.variacao_preco_pct:+.2f}%) | Var. Lucro: {_fmt_brl(res.comparativo.diferenca_lucro_reais)}"
            ]
            for l in linhas:
                c.drawString(45, y, l)
                y -= 13
            y -= 10
        c.save()
        return caminho_saida
    except ImportError:
        pass

    # Fallback: Gerador PDF 1.4 puro em Python (zero bibliotecas externas necessárias!)
    linhas_pdf = [
        "RELATORIO DE PRECIFICACAO - REFORMA TRIBUTARIA (IBS / CBS / IS)",
        f"Data de Emissao: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Base Normativa: LC 214/2025",
        "=" * 86
    ]
    for res in resultados:
        linhas_pdf.extend([
            f"PRODUTO: {res.produto.codigo} - {res.produto.descricao} | NCM: {res.produto.ncm} | CST/cClassTrib: {res.produto.cst}/{res.produto.c_class_trib}",
            f"Ano Simulado: {res.novo.ano_simulacao} | Origem: {res.novo.origem_parametros.value}",
            f"Objetivo: {res.objetivo.value}",
            f"  [ATUAL] Preco: {_fmt_brl(res.atual.preco_venda)} | Custo Liq: {_fmt_brl(res.atual.custo_efetivo_liquido)} | Trib. Venda: {_fmt_brl(res.atual.tributos_incidentes_venda)} | Lucro: {_fmt_brl(res.atual.lucro_liquido)} ({res.atual.margem_lucro_sobre_rec_liq_pct:.2f}%)",
            f"  [NOVO]  Preco: {_fmt_brl(res.novo.novo_preco_venda)} | Custo Liq: {_fmt_brl(res.novo.custo_efetivo_liquido)} | Rec. Liq: {_fmt_brl(res.novo.receita_liquida)} | Lucro: {_fmt_brl(res.novo.novo_lucro_liquido)} ({res.novo.nova_margem_sobre_rec_liq_pct:.2f}%)",
            f"  [TRIBUTOS NOVOS] CBS: {_fmt_brl(res.novo.valor_cbs)} | IBS UF: {_fmt_brl(res.novo.valor_ibs_uf)} | IBS Mun: {_fmt_brl(res.novo.valor_ibs_mun)} | IS: {_fmt_brl(res.novo.valor_is)} | Antigos/DAS: {_fmt_brl(res.novo.valor_tributos_residuais_antigos)}",
            f"  [COMPARATIVO] Dif. Preco: {_fmt_brl(res.comparativo.diferenca_preco_reais)} ({res.comparativo.variacao_preco_pct:+.2f}%) | Dif. Lucro: {_fmt_brl(res.comparativo.diferenca_lucro_reais)}",
            "-" * 86
        ])
    linhas_pdf.append("Nota: Simulacao gerencial baseada na LC 214/2025. Nao homologada pela RFB.")

    _escrever_pdf_puro(linhas_pdf, caminho_saida)
    return caminho_saida

def _escrever_pdf_puro(linhas, caminho_saida: str):
    def esc(s: str) -> str:
        s_lat = s.encode("latin-1", "replace").decode("latin-1")
        return s_lat.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    paginas = [linhas[i:i+52] for i in range(0, len(linhas), 52)] or [["Relatorio Vazio"]]
    objects = []
    objects.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

    page_obj_nums = []
    content_obj_nums = []
    next_id = 4
    for _ in paginas:
        page_obj_nums.append(next_id)
        content_obj_nums.append(next_id + 1)
        next_id += 2

    kids_str = " ".join(f"{p} 0 R" for p in page_obj_nums)
    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [ {kids_str} ] /Count {len(paginas)} >>\nendobj\n")
    objects.append("3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>\nendobj\n")

    for idx, grupo in enumerate(paginas):
        p_id = page_obj_nums[idx]
        c_id = content_obj_nums[idx]
        objects.append(
            f"{p_id} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {c_id} 0 R >>\nendobj\n"
        )
        stream_lines = ["BT", "/F1 8.5 Tf", "35 800 Td", "13 TL"]
        for l in grupo:
            stream_lines.append(f"({esc(l)}) '")
        stream_lines.append("ET")
        stream_data = "\n".join(stream_lines)
        objects.append(f"{c_id} 0 obj\n<< /Length {len(stream_data.encode('latin-1'))} >>\nstream\n{stream_data}\nendstream\nendobj\n")

    pdf_bytes = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf_bytes))
        pdf_bytes.extend(obj.encode("latin-1"))

    xref_pos = len(pdf_bytes)
    pdf_bytes.extend(f"xref\n0 {len(objects)+1}\n".encode("latin-1"))
    pdf_bytes.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_bytes.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    trailer = f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
    pdf_bytes.extend(trailer.encode("latin-1"))

    with open(caminho_saida, "wb") as f:
        f.write(pdf_bytes)

def imprimir_relatorio_navegador(resultados):
    html = gerar_html_relatorio(resultados)
    temp_path = os.path.abspath("relatorio_impressao_rtc.html")
    with open(temp_path, "w", encoding="utf-8") as f:
        f.write(html)
    webbrowser.open(f"file:///{temp_path}")
