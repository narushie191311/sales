"""
営業レポート自動生成システム - メインスクリプト

Googleスプレッドシートから営業データを取得し、
分析してLLMでレポートを生成します。
"""

import sys
import logging
from datetime import datetime
from pathlib import Path

from google_sheets_reader import GoogleSheetsReader
from analyzer import SalesAnalyzer
from report_generator import ReportGenerator
from config import settings

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('sales_report.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


def main():
    """メイン実行関数
    
    1. Googleスプレッドシートからデータを取得
    2. データを分析
    3. LLMでレポートを生成
    4. レポートを保存
    """
    logger.info("=" * 60)
    logger.info("営業レポート自動生成システムを開始します")
    logger.info("=" * 60)
    
    try:
        # 1. Googleスプレッドシートからデータを取得
        logger.info("ステップ1: Googleスプレッドシートからデータを取得中...")
        reader = GoogleSheetsReader()
        sales_data = reader.get_sales_data()
        
        if not sales_data:
            logger.error("データの取得に失敗しました")
            return 1
        
        logger.info(f"データ取得完了: {len(sales_data)} シート")
        
        # 2. データを分析
        logger.info("ステップ2: データを分析中...")
        analyzer = SalesAnalyzer(sales_data)
        analysis = analyzer.analyze()
        
        if not analysis:
            logger.error("データの分析に失敗しました")
            return 1
        
        logger.info("データ分析完了")
        
        # 3. LLMでレポートを生成
        logger.info("ステップ3: LLMでレポートを生成中...")
        report_generator = ReportGenerator()
        report = report_generator.generate_report(analysis)
        
        if not report:
            logger.error("レポートの生成に失敗しました")
            return 1
        
        logger.info("レポート生成完了")
        
        # 4. レポートを保存
        logger.info("ステップ4: レポートを保存中...")
        report_path = report_generator.save_report(report, analysis)
        
        logger.info("=" * 60)
        logger.info("営業レポート自動生成システムが正常に完了しました")
        logger.info(f"レポート保存先: {report_path}")
        logger.info("=" * 60)
        
        # レポートを標準出力にも表示
        print("\n" + "=" * 60)
        print("生成されたレポート")
        print("=" * 60)
        print(report)
        print("=" * 60)
        
        return 0
        
    except FileNotFoundError as e:
        logger.error(f"ファイルが見つかりません: {e}")
        logger.error("認証情報ファイルを確認してください")
        return 1
    except ValueError as e:
        logger.error(f"設定エラー: {e}")
        logger.error("環境変数を確認してください")
        return 1
    except Exception as e:
        logger.error(f"予期しないエラーが発生しました: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

