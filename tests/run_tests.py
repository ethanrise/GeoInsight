#!/usr/bin/env python3
"""
运行所有测试

用法:
    python run_tests.py              # 运行所有测试
    python run_tests.py test_database    # 运行单个测试文件
"""

import unittest
import sys
from pathlib import Path

if __name__ == '__main__':
    # 添加项目根目录到路径
    sys.path.insert(0, str(Path(__file__).parent.parent))
    
    # 发现并运行测试
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=Path(__file__).parent, pattern='test_*.py')
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 返回退出码
    sys.exit(0 if result.wasSuccessful() else 1)
