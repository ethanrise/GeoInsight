#!/usr/bin/env python3
"""
引用分析主入口

用法:
    python run_analysis.py "原始问题" --variants 15 --models qianwen,doubao
"""

import sys
import argparse
import logging
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from geoinsight.utils import setup_logging
from geoinsight.db.database import init_db, RunManager, VariantManager
from geoinsight.core.variant_generator import VariantGenerator
from geoinsight.core.search_runner import SearchRunner
from geoinsight.core.citation_collector import CitationCollector
from geoinsight.core.analyzer import Analyzer
from geoinsight.models.chat_qianwen import ChatQianwen
from geoinsight.models.chat_doubao import ChatDoubao

def main():
    parser = argparse.ArgumentParser(description='搜索引用分析')
    parser.add_argument('query', help='原始搜索问题')
    parser.add_argument('--variants', type=int, default=15, help='生成变体数量 (10-20)')
    parser.add_argument('--models', type=str, default='qianwen,doubao', help='使用的模型，逗号分隔')
    parser.add_argument('--system-prompt', type=str, default='你是一个专业的个人市场助理，请用简洁的语言回答用户问题。')
    parser.add_argument('--variant-model', type=str, default='qianwen', help='用于生成变体的模型')
    parser.add_argument('--debug', action='store_true', help='启用调试模式（输出详细日志）')
    args = parser.parse_args()
    
    # 初始化日志
    log_level = 'DEBUG' if args.debug else None
    logger = setup_logging(log_level)
    
    logger.info(f"开始分析：{args.query}")
    logger.info(f"参数：variants={args.variants}, models={args.models}, variant_model={args.variant_model}")
    
    # 初始化数据库
    logger.info("初始化数据库...")
    init_db()
    
    # 创建运行记录
    run_id = RunManager.create_run(args.query, args.variants)
    logger.info(f"运行记录已创建：{run_id}")
    
    # 生成变体 - 使用指定模型
    logger.info(f"生成 {args.variants} 个问句变体 (使用 {args.variant_model})...")
    model_map = {
        'qianwen': ChatQianwen,
        'doubao': ChatDoubao,
    }
    
    if args.variant_model not in model_map:
        logger.error(f"未知的变体生成模型：{args.variant_model}")
        sys.exit(1)
    
    variant_model = model_map[args.variant_model]()
    variant_gen = VariantGenerator(model=variant_model)
    variants = variant_gen.generate(args.query, args.variants)
    
    logger.info(f"成功生成 {len(variants)} 个变体")
    for i, v in enumerate(variants, 1):
        logger.debug(f"[{i}] {v}")
    
    variant_ids = []
    for i, variant in enumerate(variants):
        vid = VariantManager.add_variant(run_id, variant, i)
        variant_ids.append(vid)
        print(f"   [{i+1}] {variant[:60]}...")
    
    # 加载搜索模型
    logger.info(f"加载搜索模型：{args.models}")
    models = {}
    for model_name in args.models.split(','):
        model_name = model_name.strip()
        if model_name in model_map:
            models[model_name] = model_map[model_name]()
            logger.info(f"模型已加载：{model_name}")
        else:
            logger.warning(f"未知模型：{model_name}")
    
    if not models:
        logger.error("没有可用的搜索模型")
        sys.exit(1)
    
    # 运行搜索
    total_calls = len(variants) * len(models)
    logger.info(f"开始搜索 ({len(variants)} 问句 × {len(models)} 模型 = {total_calls} 次调用)")
    runner = SearchRunner(models)
    collector = CitationCollector()
    
    all_results = []
    success_count = 0
    error_count = 0
    
    for i, (variant, vid) in enumerate(zip(variants, variant_ids)):
        print(f"   [{i+1}/{len(variants)}] {variant[:50]}...")
        logger.debug(f"处理变体 [{i+1}/{len(variants)}]: {variant[:50]}")
        
        results = runner.run_all_models(variant, args.system_prompt)
        
        # 存储结果
        for result in results:
            result_with_vid = {**result, 'variant_id': vid}
            collector.collect_from_result(result_with_vid)
            all_results.append(result_with_vid)
            
            if result['status'] == 'success':
                success_count += 1
                logger.debug(f"搜索成功：{result['model_name']} - {len(result.get('citations', []))} 个引用")
            else:
                error_count += 1
                logger.error(f"搜索失败：{result['model_name']} - {result.get('error')}")
    
    # 分析结果
    logger.info("分析结果...")
    analyzer = Analyzer(run_id)
    analyzer.print_report()
    
    # 总结
    print(f"\n✅ 完成！Run ID: {run_id}")
    print(f"   成功：{success_count} 次，失败：{error_count} 次")
    logger.info(f"分析完成 - 成功：{success_count}, 失败：{error_count}")
    logger.info(f"查看结果：python -c \"from geoinsight.core.analyzer import Analyzer; Analyzer('{run_id}').print_report()\"")

if __name__ == '__main__':
    main()
