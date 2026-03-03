# 测试套件

## 运行测试

```bash
cd /home/ethan/projects/geoinsight-search

# 运行所有测试
python tests/run_tests.py

# 运行单个测试文件
python -m unittest tests.test_database
python -m unittest tests.test_variant_generator
python -m unittest tests.test_search_runner
python -m unittest tests.test_analyzer

# 运行单个测试用例
python -m unittest tests.test_variant_generator.TestVariantGenerator.test_generate_with_qianwen
python -m unittest tests.test_analyzer.TestAnalyzer.test_full_pipeline_small
```

## 测试文件

| 文件 | 测试内容 | API 调用 |
|------|----------|---------|
| `test_database.py` | 数据库 CRUD、统计查询 | 无 |
| `test_variant_generator.py` | 千问/豆包生成变体、变体差异性 | 有 |
| `test_search_runner.py` | 真实搜索、引用源提取、多模型并行 | 有 |
| `test_analyzer.py` | 完整流程测试、概率计算验证 | 有 |

## 注意事项

1. **测试会消耗 API 配额**，默认使用小规模数据
2. 确保 `.env` 文件配置正确：
   ```
   QIANWEN_API_KEY=xxx
   QIANWEN_BASE_URL=xxx
   DOUBAO_API_KEY=xxx
   DOUBAO_BASE_URL=xxx
   ```
3. 测试会自动创建/清理数据库 `geoinsight/db/citations.db`

## 添加新测试

1. 创建 `test_<module>.py`
2. 测试方法以 `test_` 开头
3. 使用 `print()` 输出调试信息（`-v` 参数会显示）
