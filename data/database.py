import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from core.models import SimulacaoCompletaResult

class DatabaseManager:
    def __init__(self, db_path: str = "rtc_precificador.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS historico_simulacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data_hora TEXT NOT NULL,
                    codigo_produto TEXT NOT NULL,
                    descricao_produto TEXT NOT NULL,
                    ncm TEXT,
                    ano_simulacao INTEGER NOT NULL,
                    regime_empresa TEXT NOT NULL,
                    objetivo TEXT NOT NULL,
                    preco_atual REAL NOT NULL,
                    novo_preco REAL NOT NULL,
                    variacao_preco_pct REAL NOT NULL,
                    lucro_atual REAL NOT NULL,
                    novo_lucro REAL NOT NULL,
                    carga_tributaria_nova REAL NOT NULL,
                    versao_tabela TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
            """)
            conn.commit()

    def salvar_simulacao(self, res: SimulacaoCompletaResult, input_dict: Dict[str, Any]) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            payload = {
                "inputs": input_dict,
                "resultados": {
                    "preco_atual": res.atual.preco_venda,
                    "novo_preco": res.novo.novo_preco_venda,
                    "lucro_atual": res.atual.lucro_liquido,
                    "novo_lucro": res.novo.novo_lucro_liquido,
                    "cbs": res.novo.valor_cbs,
                    "ibs_uf": res.novo.valor_ibs_uf,
                    "ibs_mun": res.novo.valor_ibs_mun,
                    "is": res.novo.valor_is,
                    "memoria": res.memoria_calculo
                }
            }
            cursor.execute("""
                INSERT INTO historico_simulacoes (
                    data_hora, codigo_produto, descricao_produto, ncm, ano_simulacao,
                    regime_empresa, objetivo, preco_atual, novo_preco, variacao_preco_pct,
                    lucro_atual, novo_lucro, carga_tributaria_nova, versao_tabela, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agora,
                res.produto.codigo,
                res.produto.descricao,
                res.produto.ncm,
                res.novo.ano_simulacao,
                input_dict.get("regime_empresa", ""),
                res.objetivo.value,
                res.atual.preco_venda,
                res.novo.novo_preco_venda,
                res.comparativo.variacao_preco_pct,
                res.atual.lucro_liquido,
                res.novo.novo_lucro_liquido,
                res.novo.total_tributos_venda,
                res.versao_tabela,
                json.dumps(payload, ensure_ascii=False)
            ))
            conn.commit()
            return cursor.lastrowid

    def listar_historico(self, limite: int = 100) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM historico_simulacoes
                ORDER BY id DESC
                LIMIT ?
            """, (limite,))
            return [dict(row) for row in cursor.fetchall()]

    def excluir_registro(self, sim_id: int):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM historico_simulacoes WHERE id = ?", (sim_id,))
            conn.commit()
