#!/usr/bin/env python3
"""
GeoInsight Search - Web 界面
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import gradio as gr
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict
import logging
from urllib.parse import urlparse

plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

from geoinsight.utils import setup_logging
from geoinsight.db.database import init_db, RunManager, VariantManager, ResultManager, CitationManager
from geoinsight.core.variant_generator import VariantGenerator
from geoinsight.core.search_runner import SearchRunner
from geoinsight.core.citation_collector import CitationCollector
from geoinsight.core.analyzer import Analyzer
from geoinsight.models.chat_qianwen import ChatQianwen
from geoinsight.models.chat_doubao import ChatDoubao

logger = setup_logging('WARNING')

AVAILABLE_MODELS = {
    'Qwen': 'qianwen',
    'Doubao': 'doubao',
}

# 统一的图表配置
CHART_CONFIG = {
    'target_bar_height_inch': 0.4,  # 每个柱子希望显示为 0.4 英寸高
    'fig_width': 14,
    'min_fig_height': 4.0,          # 图表最小高度（英寸）
    'padding_top_bottom': 0.8,      # 上下留白（英寸）
}

def create_model_chart(model_name, citations_data, top_n=15):
    if not citations_data:
        fig, ax = plt.subplots(figsize=(CHART_CONFIG['fig_width'], 6))
        ax.text(0.5, 0.5, 'No data yet', ha='center', va='center', fontsize=16, color='gray')
        ax.axis('off')
        fig.tight_layout()
        return fig
    
    sorted_data = sorted(citations_data.items(), key=lambda x: x[1], reverse=True)[:top_n]
    domains = [d[0][:60] + '...' if len(d[0]) > 60 else d[0] for d in sorted_data]
    counts = [d[1] for d in sorted_data]
    n = len(domains)
    
    # 计算所需图表高度：柱子总高 + 上下留白
    fig_height = max(CHART_CONFIG['min_fig_height'], 
                     n * CHART_CONFIG['target_bar_height_inch'] + CHART_CONFIG['padding_top_bottom'])
    
    fig, ax = plt.subplots(figsize=(CHART_CONFIG['fig_width'], fig_height))
    
    # 关键：计算 height 参数（y轴单位）
    # y 轴范围是 [0, n)，所以每个单位 = fig_height / n 英寸
    # 我们希望柱子高 target_bar_height_inch 英寸
    # 所以 height = (target_bar_height_inch) / (fig_height / n) = n * target_bar_height_inch / fig_height
    bar_height = n * CHART_CONFIG['target_bar_height_inch'] / fig_height if n > 0 else 0.5
    
    colors = plt.cm.viridis([i / max(n, 1) for i in range(n)])
    
    bars = ax.barh(range(n), counts, height=bar_height, color=colors, alpha=0.8)
    
    for i, (bar, count) in enumerate(zip(bars, counts)):
        ax.text(bar.get_width() + 0.2, i, str(count), va='center', fontsize=11, fontweight='bold')
    
    ax.set_yticks(range(n))
    ax.set_yticklabels(domains, fontsize=11)
    ax.set_xlabel('Citation Count', fontsize=13)
    ax.set_title(f'{model_name} - Top {top_n} Cited Domains', fontsize=15, fontweight='bold', pad=15)
    ax.grid(axis='x', alpha=0.3)
    ax.invert_yaxis()
    fig.tight_layout()
    
    return fig

def create_comparison_chart(model_stats):
    if not model_stats:
        fig, ax = plt.subplots(figsize=(CHART_CONFIG['fig_width'], 4))
        ax.text(0.5, 0.5, 'No data', ha='center', va='center', fontsize=16, color='gray')
        ax.axis('off')
        fig.tight_layout()
        return fig
    
    model_names = [s['model_name'] for s in model_stats]
    total_citations = [s['total_citations'] for s in model_stats]
    n = len(model_names)
    
    fig_height = max(CHART_CONFIG['min_fig_height'],
                     n * CHART_CONFIG['target_bar_height_inch'] + CHART_CONFIG['padding_top_bottom'])
    
    fig, ax = plt.subplots(figsize=(CHART_CONFIG['fig_width'], fig_height))
    
    bar_height = n * CHART_CONFIG['target_bar_height_inch'] / fig_height if n > 0 else 0.5
    
    colors = ['#4CAF50', '#2196F3', '#FF9800', '#9C27B0'][:n]
    
    bars = ax.barh(range(n), total_citations, height=bar_height, color=colors, alpha=0.8)
    
    for i, (bar, count) in enumerate(zip(bars, total_citations)):
        ax.text(bar.get_width() + 0.5, i, str(count), va='center', fontsize=13, fontweight='bold')
    
    ax.set_yticks(range(n))
    ax.set_yticklabels(model_names, fontsize=13)
    ax.set_xlabel('Total Citations', fontsize=13)
    ax.set_title('Model Citation Comparison', fontsize=15, fontweight='bold', pad=15)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    fig.tight_layout()
    
    return fig

def run_analysis(query, variant_count, selected_models, system_prompt):
    if not query or not query.strip():
        yield ("Please enter a search query", None, "Please enter a search query in the input box above", None, None, None, "")
        return
    
    if not selected_models or len(selected_models) == 0:
        yield ("Please select at least one model", None, "Please select at least one model above", None, None, None, "")
        return
    
    try:
        init_db()
        run_id = RunManager.create_run(query, variant_count)
        
        yield (f"Generating {variant_count} query variants...", None, "Generating query variants using LLM, please wait...", None, None, None, "")
        
        variant_model = ChatQianwen()
        variant_gen = VariantGenerator(model=variant_model)
        variants = variant_gen.generate(query, count=variant_count)
        
        variants_df = pd.DataFrame({
            'No.': list(range(1, len(variants) + 1)),
            'Query Variant': variants
        })
        
        yield (f"Generated {len(variants)} variants, ready to search...", variants_df, f"Variant generation complete: {len(variants)} queries", None, None, None, "")
        
        model_map = {'qianwen': ChatQianwen, 'doubao': ChatDoubao}
        models = {}
        for display_name in selected_models:
            model_key = AVAILABLE_MODELS[display_name]
            models[model_key] = model_map[model_key]()
        
        runner = SearchRunner(models, max_workers=1)
        collector = CitationCollector()
        
        variant_ids = []
        for i, variant in enumerate(variants):
            vid = VariantManager.add_variant(run_id, variant, i)
            variant_ids.append(vid)
        
        total_calls = len(variants) * len(models)
        success_count = 0
        error_count = 0
        model_citations = {model_name: defaultdict(int) for model_name in models.keys()}
        model_results = {model_name: {'total_citations': 0, 'unique_domains': set()} for model_name in models.keys()}
        
        for i, (variant, vid) in enumerate(zip(variants, variant_ids)):
            results = runner.run_all_models(variant, system_prompt)
            
            for result in results:
                result_with_vid = {**result, 'variant_id': vid}
                collector.collect_from_result(result_with_vid)
                
                if result['status'] == 'success':
                    success_count += 1
                    model_name = result['model_name']
                    for url in result.get('citations', []):
                        domain = urlparse(url).netloc
                        model_citations[model_name][domain] += 1
                        model_results[model_name]['total_citations'] += 1
                        model_results[model_name]['unique_domains'].add(domain)
                else:
                    error_count += 1
            
            comparison_chart = None
            qianwen_chart = None
            doubao_chart = None
            
            current_stats = []
            for model_name in models.keys():
                current_stats.append({
                    'model_name': model_name,
                    'total_citations': model_results[model_name]['total_citations'],
                    'unique_domains': len(model_results[model_name]['unique_domains'])
                })
            
            if current_stats:
                comparison_chart = create_comparison_chart(current_stats)
            
            if 'qianwen' in model_citations and model_citations['qianwen']:
                qianwen_chart = create_model_chart('Qwen', dict(model_citations['qianwen']))
            
            if 'doubao' in model_citations and model_citations['doubao']:
                doubao_chart = create_model_chart('Doubao', dict(model_citations['doubao']))
            
            progress_text = f"Searching... ({i+1}/{len(variants)})\nCurrent query: {variant}"
            
            yield (f"Searching... ({i+1}/{len(variants)})", variants_df, progress_text, comparison_chart, qianwen_chart, doubao_chart, "")
        
        analyzer = Analyzer(run_id)
        model_stats = analyzer.get_model_stats()
        comparison_chart = create_comparison_chart(model_stats)
        
        if 'qianwen' in model_citations and model_citations['qianwen']:
            qianwen_chart = create_model_chart('Qwen', dict(model_citations['qianwen']))
        if 'doubao' in model_citations and model_citations['doubao']:
            doubao_chart = create_model_chart('Doubao', dict(model_citations['doubao']))
        
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append(f"CITATION ANALYSIS REPORT - Run ID: {run_id[:8]}...")
        report_lines.append("=" * 80)
        report_lines.append("")
        report_lines.append("[MODEL CITATION STATISTICS]")
        report_lines.append("-" * 60)
        for stat in model_stats:
            report_lines.append(f"  Model: {stat['model_name']}")
            report_lines.append(f"    - Total Citations: {stat['total_citations']}")
            report_lines.append(f"    - Unique Domains: {stat['unique_domains']}")
            report_lines.append(f"    - Query Count: {stat['total_results']}")
            report_lines.append("")
        report_lines.append("")
        report_lines.append("[TOP CITED DOMAINS BY MODEL]")
        report_lines.append("-" * 60)
        for model_name in models.keys():
            report_lines.append(f"\n  {model_name.upper()}:")
            total = model_results[model_name]['total_citations']
            sorted_cites = sorted(model_citations[model_name].items(), key=lambda x: x[1], reverse=True)[:15]
            if sorted_cites and total > 0:
                report_lines.append(f"    {'Rank':<5} {'Citations':>10} {'Percentage':>12}  {'Domain'}")
                report_lines.append(f"    {'-'*5} {'-'*10} {'-'*12}  {'-'*60}")
                for rank, (domain, count) in enumerate(sorted_cites, 1):
                    percentage = (count / total) * 100
                    report_lines.append(f"    {rank:<5} {count:>10} {percentage:>11.1f}%  {domain}")
            else:
                report_lines.append("    No citation data")
        report_lines.append("")
        report_lines.append("=" * 80)
        report_lines.append(f"COMPLETE! Success: {success_count}, Failed: {error_count}, Total: {total_calls}")
        report_lines.append("=" * 80)
        
        report = "\n".join(report_lines)
        
        yield (f"Analysis Complete! Run ID: {run_id[:8]}... (Success: {success_count}/{total_calls})", variants_df, f"Complete! Success: {success_count}, Failed: {error_count}", comparison_chart, qianwen_chart, doubao_chart, report)
        
    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}")
        import traceback
        error_report = f"ERROR:\n{str(e)}\n\n{traceback.format_exc()}"
        yield (f"Error: {str(e)}", None, f"Error occurred: {str(e)}", None, None, None, error_report)


def create_demo():
    with gr.Blocks(title="GeoInsight Search", css="""
        #report-output {
            max-height: 600px !important;
            overflow-y: auto !important;
        }
    """) as demo:
        gr.Markdown("""
        # GeoInsight Search - LLM Citation Analysis
        
        Analyze search citation behavior preferences of different LLMs through multi-round variant queries.
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### Configuration")
                query_input = gr.Textbox(label="Search Query", placeholder="e.g., Find Dongguan solid wood furniture manufacturers with contact info and address", lines=3)
                variant_count = gr.Slider(minimum=5, maximum=20, value=10, step=1, label="Number of Variants")
                model_checkboxes = gr.CheckboxGroup(choices=list(AVAILABLE_MODELS.keys()), value=['Qwen'], label="Select Models")
                system_prompt = gr.Textbox(label="System Prompt", value="You are a professional personal market assistant. Please answer user questions concisely.", lines=2)
                run_btn = gr.Button("Start Analysis", variant="primary", size="lg")
            
            with gr.Column(scale=2):
                gr.Markdown("### Analysis Results")
                status_output = gr.Textbox(label="Status", interactive=False)
                progress_output = gr.Textbox(label="Progress", interactive=False, lines=3)
                
                with gr.Tab("Query Variants"):
                    variants_table = gr.DataFrame(headers=["No.", "Query Variant"], label="Generated Query Variants")
                
                with gr.Tab("Citation Statistics"):
                    gr.Markdown("#### Model Comparison")
                    comparison_chart = gr.Plot(label="Model Citation Comparison")
                    gr.Markdown("#### Top Cited Domains by Model (Real-time Update)")
                    qianwen_chart = gr.Plot(label="Qwen - Top Cited Domains")
                    doubao_chart = gr.Plot(label="Doubao - Top Cited Domains")
                
                with gr.Tab("Detailed Report"):
                    # report_output = gr.Textbox(label="Analysis Report", lines=40, max_lines=200, elem_id="report-output")
                    report_output = gr.Textbox(
                                        label="Analysis Report",
                                        lines=35,
                                        max_lines=1000,
                                        elem_id="report-output",
                                        interactive=False
                                    )
        
        run_btn.click(fn=run_analysis, inputs=[query_input, variant_count, model_checkboxes, system_prompt], outputs=[status_output, variants_table, progress_output, comparison_chart, qianwen_chart, doubao_chart, report_output])
        
        gr.Markdown("### Example Queries")
        gr.Examples(examples=[
            ["Find Dongguan solid wood furniture manufacturers with contact info and address", 10, ['Qwen']],
            ["Beijing tourist attractions recommendation with ticket prices and opening hours", 8, ['Qwen', 'Doubao']],
            ["Shanghai best dental hospital ranking with patient reviews", 12, ['Qwen']],
        ], inputs=[query_input, variant_count, model_checkboxes])
    
    return demo


if __name__ == "__main__":
    demo = create_demo()
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)
