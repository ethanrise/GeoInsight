#!/usr/bin/env python3
"""
测试变体生成模块 - 真实 API 调用
"""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from geoinsight.core.variant_generator import VariantGenerator
from geoinsight.models.chat_qianwen import ChatQianwen
from geoinsight.models.chat_doubao import ChatDoubao


class TestVariantGenerator(unittest.TestCase):
    
    def test_generate_with_qianwen(self):
        """测试千问生成变体"""
        model = ChatQianwen()
        generator = VariantGenerator(model=model)
        
        variants = generator.generate("东莞实木家具厂商有哪些", count=10)
        
        print(f"\n千问生成了 {len(variants)} 个变体:")
        for i, v in enumerate(variants, 1):
            print(f"  {i}. {v}")
        
        self.assertGreater(len(variants), 0, "应该生成至少一个变体")
        self.assertLessEqual(len(variants), 10, "变体数量不应超过请求数量")
        
        # 验证每个变体都有意义
        for v in variants:
            self.assertGreater(len(v), 5, f"变体太短：{v}")
            self.assertIn("东莞", v, f"变体应该包含关键词'东莞'：{v}")
            self.assertIn("家具", v, f"变体应该包含关键词'家具'：{v}")
    
    def test_generate_with_doubao(self):
        """测试豆包生成变体"""
        model = ChatDoubao()
        generator = VariantGenerator(model=model)
        
        variants = generator.generate("东莞实木家具厂商有哪些", count=10)
        
        print(f"\n豆包生成了 {len(variants)} 个变体:")
        for i, v in enumerate(variants, 1):
            print(f"  {i}. {v}")
        
        self.assertGreater(len(variants), 0, "应该生成至少一个变体")
        
        # 验证每个变体都有意义
        for v in variants:
            self.assertGreater(len(v), 5, f"变体太短：{v}")
    
    def test_generate_different_variants(self):
        """测试生成的变体确实不同"""
        model = ChatQianwen()
        generator = VariantGenerator(model=model)
        
        variants = generator.generate("北京旅游景点推荐", count=8)
        
        print(f"\n生成的变体:")
        for i, v in enumerate(variants, 1):
            print(f"  {i}. {v}")
        
        # 验证变体之间不重复
        unique_variants = set(variants)
        self.assertEqual(len(unique_variants), len(variants), 
            "生成的变体应该有差异，不应该重复")


if __name__ == '__main__':
    unittest.main()
