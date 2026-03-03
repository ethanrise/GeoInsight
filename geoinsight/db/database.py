import sqlite3
import os
import logging
from typing import List, Dict, Optional
from datetime import datetime
import uuid
from urllib.parse import urlparse
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 数据库路径（从 .env 读取，默认在 db 目录下）
DB_PATH = os.getenv('SQLITE_DB_PATH', os.path.join(os.path.dirname(__file__), 'citations.db'))

# 确保数据库目录存在
db_dir = os.path.dirname(os.path.abspath(DB_PATH))
os.makedirs(db_dir, exist_ok=True)

# 配置日志
logger = logging.getLogger(__name__)

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库，创建表"""
    logger.info(f"初始化数据库：{DB_PATH}")
    conn = get_connection()
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    logger.info("数据库初始化完成")

class RunManager:
    """管理分析运行记录"""
    
    @staticmethod
    def create_run(original_query: str, variant_count: int = 0) -> str:
        run_id = str(uuid.uuid4())
        conn = get_connection()
        conn.execute(
            "INSERT INTO runs (run_id, original_query, variant_count) VALUES (?, ?, ?)",
            (run_id, original_query, variant_count)
        )
        conn.commit()
        conn.close()
        logger.debug(f"创建运行记录：{run_id}")
        return run_id
    
    @staticmethod
    def get_run(run_id: str) -> Optional[Dict]:
        conn = get_connection()
        row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

class VariantManager:
    """管理问句变体"""
    
    @staticmethod
    def add_variant(run_id: str, variant_query: str, variant_index: int) -> str:
        variant_id = str(uuid.uuid4())
        conn = get_connection()
        conn.execute(
            "INSERT INTO variants (variant_id, run_id, variant_query, variant_index) VALUES (?, ?, ?, ?)",
            (variant_id, run_id, variant_query, variant_index)
        )
        conn.execute("UPDATE runs SET variant_count = variant_count + 1 WHERE run_id = ?", (run_id,))
        conn.commit()
        conn.close()
        logger.debug(f"添加变体：{variant_id}")
        return variant_id
    
    @staticmethod
    def get_variants(run_id: str) -> List[Dict]:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM variants WHERE run_id = ? ORDER BY variant_index",
            (run_id,)
        ).fetchall()
        conn.close()
        return [dict(row) for row in rows]

class ResultManager:
    """管理模型调用结果"""
    
    @staticmethod
    def add_result(variant_id: str, model_name: str, answer: str = None, 
                   status: str = 'success', error_message: str = None) -> str:
        result_id = str(uuid.uuid4())
        conn = get_connection()
        conn.execute(
            "INSERT INTO results (result_id, variant_id, model_name, answer, status, error_message) VALUES (?, ?, ?, ?, ?, ?)",
            (result_id, variant_id, model_name, answer, status, error_message)
        )
        conn.commit()
        conn.close()
        logger.debug(f"添加结果：{result_id} ({model_name})")
        return result_id
    
    @staticmethod
    def get_results(variant_id: str) -> List[Dict]:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM results WHERE variant_id = ?",
            (variant_id,)
        ).fetchall()
        conn.close()
        return [dict(row) for row in rows]

class CitationManager:
    """管理引用源"""
    
    @staticmethod
    def add_citation(result_id: str, url: str, position: int = 0) -> str:
        citation_id = str(uuid.uuid4())
        domain = urlparse(url).netloc
        
        conn = get_connection()
        conn.execute(
            "INSERT INTO citations (citation_id, result_id, url, domain, position) VALUES (?, ?, ?, ?, ?)",
            (citation_id, result_id, url, domain, position)
        )
        conn.commit()
        conn.close()
        return citation_id
    
    @staticmethod
    def add_citations(result_id: str, urls: List[str]):
        """批量添加引用"""
        for i, url in enumerate(urls):
            CitationManager.add_citation(result_id, url, position=i)
        logger.debug(f"添加 {len(urls)} 个引用到 {result_id}")
    
    @staticmethod
    def get_citations(result_id: str) -> List[Dict]:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM citations WHERE result_id = ?",
            (result_id,)
        ).fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_domain_stats(run_id: str) -> List[Dict]:
        """获取域名统计：每个域名被引用的次数"""
        conn = get_connection()
        query = """
        SELECT 
            c.domain,
            COUNT(*) as citation_count,
            COUNT(DISTINCT r.model_name) as models_used,
            GROUP_CONCAT(DISTINCT r.model_name) as model_list
        FROM citations c
        JOIN results r ON c.result_id = r.result_id
        JOIN variants v ON r.variant_id = v.variant_id
        WHERE v.run_id = ?
        GROUP BY c.domain
        ORDER BY citation_count DESC
        """
        rows = conn.execute(query, (run_id,)).fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_model_citation_stats(run_id: str) -> List[Dict]:
        """获取每个模型的引用统计"""
        conn = get_connection()
        query = """
        SELECT 
            r.model_name,
            COUNT(DISTINCT c.citation_id) as total_citations,
            COUNT(DISTINCT c.domain) as unique_domains,
            COUNT(DISTINCT r.result_id) as total_results
        FROM results r
        LEFT JOIN citations c ON r.result_id = c.result_id
        JOIN variants v ON r.variant_id = v.variant_id
        WHERE v.run_id = ?
        GROUP BY r.model_name
        """
        rows = conn.execute(query, (run_id,)).fetchall()
        conn.close()
        return [dict(row) for row in rows]
