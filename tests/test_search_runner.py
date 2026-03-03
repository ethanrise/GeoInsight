#!/usr/bin/env python3
"""
测试搜索执行模块 - 真实 API 调用
"""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from geoinsight.core.search_runner import SearchRunner
from geoinsight.models.chat_qianwen import ChatQianwen
from geoinsight.models.chat_doubao import ChatDoubao


class TestSearchRunner(unittest.TestCase):
    
    def test_run_single_qianwen(self):
        """测试千问单次搜索"""
        model = ChatQianwen()
        runner = SearchRunner({'qianwen': model})
        
        result = runner.run_single(
            "帮我找几家东莞实木家具厂商",
            "qianwen",
            "你是一个专业的市场助理"
        )
        
        print(f"\n千问搜索结果:")
        print(f"  状态：{result['status']}")
        print(f"  回答：{result['answer'][:100] if result['answer'] else 'None'}...")
        print(f"  引用源：{len(result['citations'])} 个")
        for url in result['citations'][:5]:
            print(f"    - {url}")
        
        self.assertEqual(result['status'], 'success', f"搜索失败：{result.get('error')}")
        self.assertIsNotNone(result['answer'], "应该有回答内容")
        self.assertGreater(len(result['answer']), 10, "回答内容太短")
    
    def test_run_single_doubao(self):
        """测试豆包单次搜索"""
        model = ChatDoubao()
        runner = SearchRunner({'doubao': model})
        
        result = runner.run_single(
            "帮我找几家东莞实木家具厂商",
            "doubao",
            "你是一个专业的市场助理"
        )
        
        print(f"\n豆包搜索结果:")
        print(f"  状态：{result['status']}")
        print(f"  回答：{result['answer'][:100] if result['answer'] else 'None'}...")
        print(f"  引用源：{len(result['citations'])} 个")
        for url in result['citations'][:5]:
            print(f"    - {url}")
        
        self.assertEqual(result['status'], 'success', f"搜索失败：{result.get('error')}")
        self.assertIsNotNone(result['answer'], "应该有回答内容")
    
    def test_run_all_models(self):
        """测试并行调用多个模型"""
        models = {
            'qianwen': ChatQianwen(),
            'doubao': ChatDoubao()
        }
        runner = SearchRunner(models, max_workers=2)
        
        results = runner.run_all_models(
            "东莞实木家具厂商联系方式",
            "提供准确的厂商信息"
        )
        
        print(f"\n多模型搜索结果:")
        for result in results:
            print(f"\n  [{result['model_name']}]")
            print(f"    状态：{result['status']}")
            print(f"    引用源：{len(result['citations'])} 个")
            if result['citations']:
                print(f"    第一个引用：{result['citations'][0]}")
        
        self.assertEqual(len(results), 2, "应该返回两个模型的结果")
        
        for result in results:
            self.assertEqual(result['status'], 'success', 
                f"{result['model_name']} 搜索失败：{result.get('error')}")
    
    def test_empty_citations(self):
        """测试没有引用源的情况（某些问题可能不需要引用）"""
        model = ChatQianwen()
        runner = SearchRunner({'qianwen': model})
        
        # 通用问题，可能不需要引用
        result = runner.run_single(
            "1+1 等于几",
            "qianwen"
        )
        
        print(f"\n无引用测试结果:")
        print(f"  状态：{result['status']}")
        print(f"  引用源：{len(result['citations'])} 个")
        
        # 这种情况可能成功但没有引用，是正常的
        self.assertEqual(result['status'], 'success')


if __name__ == '__main__':
    unittest.main()
