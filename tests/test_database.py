#!/usr/bin/env python3
"""
测试数据库操作模块
"""

import unittest
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from geoinsight.db.database import (
    init_db, get_connection,
    RunManager, VariantManager, ResultManager, CitationManager
)

class TestDatabase(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        """测试前初始化数据库"""
        init_db()
    
    def setUp(self):
        """每个测试前清理数据"""
        conn = get_connection()
        conn.execute("DELETE FROM citations")
        conn.execute("DELETE FROM results")
        conn.execute("DELETE FROM variants")
        conn.execute("DELETE FROM runs")
        conn.commit()
        conn.close()
    
    def test_create_run(self):
        """测试创建运行记录"""
        run_id = RunManager.create_run("测试问题", 5)
        self.assertIsNotNone(run_id)
        
        run = RunManager.get_run(run_id)
        self.assertIsNotNone(run)
        self.assertEqual(run['original_query'], "测试问题")
        self.assertEqual(run['variant_count'], 5)
    
    def test_add_variant(self):
        """测试添加变体"""
        run_id = RunManager.create_run("测试问题")
        
        variant_id = VariantManager.add_variant(run_id, "变体问题 1", 0)
        self.assertIsNotNone(variant_id)
        
        variants = VariantManager.get_variants(run_id)
        self.assertEqual(len(variants), 1)
        self.assertEqual(variants[0]['variant_query'], "变体问题 1")
        self.assertEqual(variants[0]['variant_index'], 0)
    
    def test_add_result(self):
        """测试添加结果"""
        run_id = RunManager.create_run("测试问题")
        variant_id = VariantManager.add_variant(run_id, "变体问题", 0)
        
        result_id = ResultManager.add_result(
            variant_id=variant_id,
            model_name="qianwen",
            answer="这是回答",
            status="success"
        )
        self.assertIsNotNone(result_id)
        
        results = ResultManager.get_results(variant_id)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['model_name'], "qianwen")
        self.assertEqual(results[0]['answer'], "这是回答")
    
    def test_add_citations(self):
        """测试批量添加引用"""
        run_id = RunManager.create_run("测试问题")
        variant_id = VariantManager.add_variant(run_id, "变体问题", 0)
        result_id = ResultManager.add_result(variant_id, "qianwen", "回答")
        
        urls = [
            "https://www.example.com/page1",
            "https://www.example.com/page2",
            "https://zhuanlan.zhihu.com/article"
        ]
        CitationManager.add_citations(result_id, urls)
        
        citations = CitationManager.get_citations(result_id)
        self.assertEqual(len(citations), 3)
        self.assertEqual(citations[0]['domain'], "www.example.com")
        self.assertEqual(citations[2]['domain'], "zhuanlan.zhihu.com")
    
    def test_domain_stats(self):
        """测试域名统计"""
        run_id = RunManager.create_run("测试问题")
        
        # 创建两个变体
        vid1 = VariantManager.add_variant(run_id, "变体 1", 0)
        vid2 = VariantManager.add_variant(run_id, "变体 2", 1)
        
        # 变体 1: qianwen 引用 example.com 2 次
        rid1 = ResultManager.add_result(vid1, "qianwen", "回答 1")
        CitationManager.add_citations(rid1, [
            "https://www.example.com/a",
            "https://www.example.com/b"
        ])
        
        # 变体 2: qianwen 引用 example.com 1 次，zhihu.com 1 次
        rid2 = ResultManager.add_result(vid2, "qianwen", "回答 2")
        CitationManager.add_citations(rid2, [
            "https://www.example.com/c",
            "https://zhuanlan.zhihu.com/article"
        ])
        
        stats = CitationManager.get_domain_stats(run_id)
        self.assertEqual(len(stats), 2)
        self.assertEqual(stats[0]['domain'], "www.example.com")
        self.assertEqual(stats[0]['citation_count'], 3)
    
    def test_model_citation_stats(self):
        """测试模型引用统计"""
        run_id = RunManager.create_run("测试问题")
        vid = VariantManager.add_variant(run_id, "变体", 0)
        
        # qianwen: 3 个引用
        rid1 = ResultManager.add_result(vid, "qianwen", "回答")
        CitationManager.add_citations(rid1, [
            "https://a.com/1", "https://b.com/2", "https://c.com/3"
        ])
        
        # doubao: 2 个引用
        rid2 = ResultManager.add_result(vid, "doubao", "回答")
        CitationManager.add_citations(rid2, [
            "https://d.com/4", "https://e.com/5"
        ])
        
        stats = CitationManager.get_model_citation_stats(run_id)
        self.assertEqual(len(stats), 2)
        
        qianwen_stat = next(s for s in stats if s['model_name'] == 'qianwen')
        self.assertEqual(qianwen_stat['total_citations'], 3)

if __name__ == '__main__':
    unittest.main()
