"""
Googleスプレッドシート読み取りモジュール

Google Sheets APIを使用してスプレッドシートから営業データを取得します。
認証、データ取得、データクリーニング機能を提供します。
"""

import os
import pickle
from typing import Dict, List, Any, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pandas as pd
import logging

from config import settings

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Google Sheets APIのスコープ
SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']


class GoogleSheetsReader:
    """Googleスプレッドシート読み取りクラス
    
    Google Sheets APIを使用してスプレッドシートからデータを取得します。
    OAuth2認証をサポートし、認証情報の自動更新も行います。
    """
    
    def __init__(self, spreadsheet_id: Optional[str] = None, credentials_path: Optional[str] = None):
        """GoogleSheetsReaderの初期化
        
        Args:
            spreadsheet_id: スプレッドシートID（Noneの場合は設定ファイルから読み込み）
            credentials_path: 認証情報ファイルのパス（Noneの場合は設定ファイルから読み込み）
        """
        self.spreadsheet_id = spreadsheet_id or settings.google_sheets_id
        self.credentials_path = credentials_path or settings.google_credentials_path
        self.token_path = settings.google_token_path
        self.service = None
        self._authenticate()
    
    def _authenticate(self) -> None:
        """Google Sheets APIの認証を実行
        
        OAuth2フローを使用して認証を行い、認証情報を保存します。
        既存のトークンがある場合はそれを使用し、期限切れの場合は自動更新します。
        
        Raises:
            FileNotFoundError: 認証情報ファイルが見つからない場合
            Exception: 認証に失敗した場合
        """
        creds = None
        
        # 既存のトークンファイルを確認
        if os.path.exists(self.token_path):
            try:
                creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
                logger.info("既存のトークンファイルを読み込みました")
            except Exception as e:
                logger.warning(f"トークンファイルの読み込みに失敗: {e}")
        
        # トークンが無効または存在しない場合は再認証
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    logger.info("トークンを更新しました")
                except Exception as e:
                    logger.error(f"トークンの更新に失敗: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"認証情報ファイルが見つかりません: {self.credentials_path}\n"
                        "Google Cloud Consoleから認証情報をダウンロードしてください。"
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)
                logger.info("新しい認証を実行しました")
            
            # トークンを保存
            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())
            logger.info(f"トークンを保存しました: {self.token_path}")
        
        # APIサービスを構築
        try:
            self.service = build('sheets', 'v4', credentials=creds)
            logger.info("Google Sheets APIサービスを構築しました")
        except Exception as e:
            logger.error(f"APIサービスの構築に失敗: {e}")
            raise
    
    def read_range(self, range_name: str) -> List[List[Any]]:
        """指定された範囲のデータを読み取る
        
        Args:
            range_name: 読み取る範囲（例: 'シート1!A1:Z100'）
        
        Returns:
            セルの値の2次元リスト
        
        Raises:
            HttpError: API呼び出しに失敗した場合
        """
        try:
            sheet = self.service.spreadsheets()
            result = sheet.values().get(
                spreadsheetId=self.spreadsheet_id,
                range=range_name
            ).execute()
            values = result.get('values', [])
            logger.info(f"範囲 '{range_name}' から {len(values)} 行を取得しました")
            return values
        except HttpError as error:
            logger.error(f"データの取得に失敗: {error}")
            raise
    
    def read_sheet(self, sheet_name: str) -> pd.DataFrame:
        """シート全体を読み取ってDataFrameとして返す
        
        Args:
            sheet_name: シート名
        
        Returns:
            データを含むDataFrame
        """
        try:
            # まずシートの範囲を確認
            sheet_metadata = self.service.spreadsheets().get(
                spreadsheetId=self.spreadsheet_id
            ).execute()
            
            # シートの存在確認
            sheet_found = False
            for sheet in sheet_metadata.get('sheets', []):
                if sheet['properties']['title'] == sheet_name:
                    sheet_found = True
                    break
            
            if not sheet_found:
                logger.warning(f"シート '{sheet_name}' が見つかりません")
                return pd.DataFrame()
            
            # データを読み取る（大きな範囲を指定）
            range_name = f"{sheet_name}!A1:Z1000"
            values = self.read_range(range_name)
            
            if not values:
                logger.warning(f"シート '{sheet_name}' にデータがありません")
                return pd.DataFrame()
            
            # 最初の行をヘッダーとして使用
            if len(values) > 0:
                headers = values[0]
                data = values[1:] if len(values) > 1 else []
                
                # データの長さを揃える
                max_len = len(headers)
                for row in data:
                    while len(row) < max_len:
                        row.append('')
                
                df = pd.DataFrame(data, columns=headers)
                logger.info(f"シート '{sheet_name}' をDataFrameとして読み込みました: {df.shape}")
                return df
            else:
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"シート '{sheet_name}' の読み込みに失敗: {e}")
            raise
    
    def get_sales_data(self) -> Dict[str, pd.DataFrame]:
        """営業データを取得
        
        スプレッドシートから主要な営業データを取得します。
        
        Returns:
            シート名をキー、DataFrameを値とする辞書
        """
        logger.info("営業データの取得を開始します")
        
        # 主要なシートを読み取る
        sheets_to_read = [
            "00_営業進捗",  # メインの営業進捗シート
        ]
        
        data = {}
        for sheet_name in sheets_to_read:
            try:
                df = self.read_sheet(sheet_name)
                if not df.empty:
                    data[sheet_name] = df
                    logger.info(f"シート '{sheet_name}' を取得しました")
            except Exception as e:
                logger.error(f"シート '{sheet_name}' の取得に失敗: {e}")
        
        return data

