#!/usr/bin/env python3
"""
测试分析模块 - 真实 API 调用 + 完整流程
"""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from geoinsight.db.database import init_db, RunManager, VariantManager, ResultManager, CitationManager
from geoinsight.core.variant_generator import VariantGenerator
from geoinsight.core.search_runner import SearchRunner
from geoinsight.core.citation_collector import CitationCollector
from geoinsight.core.analyzer import Analyzer
from geoinsight.models.chat_qianwen import ChatQianwen
from geoinsight.models.chat_doubao import ChatDoubao


class TestAnalyzer(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        """测试前初始化数据库"""
        init_db()
    
    def setUp(self):
        """每个测试前清理数据"""
        from geoinsight.db.database import get_connection
        conn = get_connection()
        conn.execute("DELETE FROM citations")
        conn.execute("DELETE FROM results")
        conn.execute("DELETE FROM variants")
        conn.execute("DELETE FROM runs")
        conn.commit()
        conn.close()
    
    def test_full_pipeline_small(self):
        """测试完整流程：生成变体 → 搜索 → 分析（小规模）"""
        print("\n" + "="*60)
        print("完整流程测试")
        print("="*60)
        
        # 1. 创建运行记录
        query = "东莞实木家具厂商"
        run_id = RunManager.create_run(query, 3)
        print(f"\n1️⃣  创建运行记录：{run_id}")
        
        # 2. 生成变体（只用 3 个，节省时间）
        print(f"\n2️⃣  生成变体...")
        model = ChatQianwen()
        generator = VariantGenerator(model=model)
        variants = generator.generate(query, count=3)
        
        variant_ids = []
        for i, v in enumerate(variants):
            vid = VariantManager.add_variant(run_id, v, i)
            variant_ids.append(vid)
            print(f"   [{i+1}] {v}")
        
        # 3. 执行搜索（只用千问，节省时间）
        print(f"\n3️⃣  执行搜索...")
        models = {'qianwen': ChatQianwen()}
        runner = SearchRunner(models)
        collector = CitationCollector()
        
        for i, (variant, vid) in enumerate(zip(variants, variant_ids)):
            print(f"   [{i+1}/{len(variants)}] {variant[:40]}...")
            results = runner.run_all_models(variant, "提供准确的厂商信息")
            
            for result in results:
                result_with_vid = {**result, 'variant_id': vid}
                collector.collect_from_result(result_with_vid)
        
        # 4. 分析结果
        print(f"\n4️⃣  分析结果...")
        analyzer = Analyzer(run_id)
        analyzer.print_report()
        
        # 5. 验证
        model_stats = analyzer.get_model_stats()
        self.assertGreater(len(model_stats), 0, "应该有模型统计")
        
        qianwen_stat = next((s for s in model_stats if s['model_name'] == 'qianwen'), None)
        self.assertIsNotNone(qianwen_stat, "应该有千问的统计")
        self.assertGreater(qianwen_stat['total_citations'], 0, "应该有引用源")
    
    def test_citation_probability_calculation(self):
        """测试引用概率计算是否正确"""
        print("\n" + "="*60)
        print("引用概率计算测试")
        print("="*60)
        
        run_id = RunManager.create_run("测试", 2)
        
        # 手动创建数据：qianwen 2 次查询，共 5 个引用
        vid1 = VariantManager.add_variant(run_id, "变体 1", 0)
        rid1 = ResultManager.add_result(vid1, "qianwen", "回答 1")
        CitationManager.add_citations(rid1, [
            "https://a.com/1",
            "https://a.com/2",
            "https://b.com/1"
        ])
        
        vid2 = VariantManager.add_variant(run_id, "变体 2", 1)
        rid2 = ResultManager.add_result(vid2, "qianwen", "回答 2")
        CitationManager.add_citations(rid2, [
            "https://a.com/3",
            "https://c.com/1"
        ])
        
        analyzer = Analyzer(run_id)
        probs = analyzer.get_citation_probability()
        
        print(f"\n概率计算结果:")
        for p in probs:
            print(f"  {p['model_name']} → {p['domain']}: {p['probability']:.2%} ({p['citation_count']}/{p['total_citations']})")
        
        # a.com 出现 3 次，总共 5 个引用，概率应该是 60%
        a_com_prob = next(p for p in probs if p['domain'] == 'a.com')
        self.assertAlmostEqual(a_com_prob['probability'], 0.6, places=2,
            msg="a.com 的概率应该是 60%")
        
        # 验证概率总和为 1
        total_prob = sum(p['probability'] for p in probs)
        self.assertAlmostEqual(total_prob, 1.0, places=2,
            msg=f"概率总和应该是 1，实际是{total_prob}")


if __name__ == '__main__':
    unittest.main()
