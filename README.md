# Precificador & Análise de Rentabilidade — Reforma Tributária (IBS / CBS / IS)

Aplicação desktop desenvolvida em Python para auxiliar empresas, contadores e analistas financeiros na formação de preços de venda e preservação de margens de lucro diante da Reforma Tributária do Consumo (**EC 132/2023** e **LC 214/2025**).

> **Aviso Legal:** Esta ferramenta possui finalidade exclusivamente gerencial e de simulação financeira, baseada na metodologia documentada na LC 214/2025 e nos repositórios abertos da Receita Federal do Brasil. Não constitui software oficial nem homologado pela RFB.

---

## Principais Funcionalidades

* **Separação Tributária Completa:** Campos independentes para **CBS**, **IBS Estadual**, **IBS Municipal** e **Imposto Seletivo (IS)**, respeitando suas bases de cálculo específicas (incluindo a incidência do IS na base de cálculo de IBS e CBS).
* **Três Objetivos de Precificação:**
  1. **Manter o Lucro Líquido em Reais (R$):** Calcula o novo preço necessário para preservar exatamente o mesmo ganho unitário atual.
  2. **Manter a Margem Percentual (%):** Preserva a rentabilidade percentual sobre a receita líquida da operação.
  3. **Manter o Preço de Venda Atual:** Simula o impacto direto no lucro líquido caso o preço ao consumidor não seja alterado.
* **Regimes Tributários e Regras de Crédito:** Tratamento diferenciado para **Lucro Real**, **Lucro Presumido** e **Simples Nacional** (modalidade DAS unificado vs. opção híbrida por fora), com suporte a crédito integral, crédito parcial, sem crédito e bloqueio automático de apropriação indevida.
* **Simulação da Transição (2026 a 2033):** Aplica o cronograma gradual de extinção de PIS/COFINS/ICMS/ISS e entrada progressiva de CBS e IBS, identificando parâmetros oficiais e estimados.
* **Classificação Fiscal de Produtos:** Suporte a **NCM**, **NBS**, **CST** e **cClassTrib** com aplicação automática de reduções legais (ex: Cesta Básica 100%, Saúde/Educação 60%).
* **Integração Opcional com a API da Receita Federal:** Preparado para se conectar localmente aos microserviços abertos em Java da RFB (`calculadora-rtc-regime-regular` e `calculadora-rtc-simples-nacional`), com fallback automático para o motor algébrico local.
* **Análise Multi-Produtos, Histórico e Relatórios:** Comparação lado a lado de múltiplos itens, gráfico comparativo, persistência em **SQLite**, memória detalhada de cálculo, impressão e exportação em **PDF**.

---

## Estrutura do Projeto

```text
RTC_Precificador_Pro/
├── main.py                      # Ponto de entrada da aplicação gráfica
├── gerar_exe.bat                # Script Windows para rodar testes e compilar o .exe
├── core/
│   ├── models.py                # Modelos de dados (Regimes, Créditos, Objetivos, Cenários)
│   ├── tax_tables.py            # Cronograma de transição (2026-2033), CST, cClassTrib e NCM
│   └── calculator_engine.py     # Motor algébrico de precificação, créditos e cascata do IS
├── integration/
│   └── rfb_client.py            # Cliente REST para integração com APIs locais da RFB
├── data/
│   └── database.py              # Persistência local em SQLite (histórico de simulações)
├── reports/
│   └── exporter.py              # Gerador de relatórios em PDF e HTML imprimível
├── ui/
│   └── app_gui.py               # Interface gráfica desktop em Tkinter (5 etapas)
└── tests/
    └── test_suite.py            # Suíte de testes unitários automatizados
```

---

## Pré-requisitos e Instalação

O sistema utiliza apenas bibliotecas padrão do Python 3.10+ (`tkinter`, `sqlite3`, `urllib`, `unittest`), não exigindo instalação de pacotes externos para execução.

### 1. Clonar o repositório
```bash
git clone https://github.com/maique-eng/precificador-reforma-tributaria-rtc.git
cd precificador-reforma-tributaria-rtc
```

### 2. Executar os testes automatizados
```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

### 3. Executar a aplicação
```bash
python main.py
```

### 4. Gerar o executável (`.exe`) no Windows
Dê um duplo clique no arquivo **`gerar_exe.bat`** ou execute no terminal:
```cmd
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "Calculadora_Precificacao_RTC_Pro" --paths "." main.py
```
O executável será gerado em `dist/Calculadora_Precificacao_RTC_Pro.exe`.

---

## Referências Técnicas

* [Receita Federal — Calculadora RTC Regime Regular](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular)
* [Receita Federal — Calculadora RTC Simples Nacional](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional)
* Lei Complementar nº 214/2025 e Emenda Constitucional nº 132/2023

---

## Licença

Distribuído sob a licença MIT.
