# 営業レポート自動生成システム

Googleスプレッドシートから営業データを取得し、LLM（OpenAI/Gemini）を使用して社長向けの日次レポートを自動生成するシステムです。

## 機能

- 📊 Googleスプレッドシートから営業データを自動取得
- 📈 達成率、GAP、トレンドの自動分析
- 🤖 LLMによる自然言語レポート生成
- ⚠️ 懸念点とツッコミポイントの自動抽出
- 🔄 GitHub Actionsによる毎日の自動実行
- 📝 Markdown形式のレポート出力

## セットアップ

### 1. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 2. Google認証の設定

1. [Google Cloud Console](https://console.cloud.google.com/)でプロジェクトを作成
2. Google Sheets APIを有効化
3. OAuth2認証情報を作成（デスクトップアプリケーション）
4. 認証情報を`credentials.json`として保存

### 3. 環境変数の設定

`.env.example`をコピーして`.env`を作成し、必要な値を設定：

```bash
cp .env.example .env
```

`.env`ファイルを編集：

```env
GOOGLE_SHEETS_ID=your_spreadsheet_id
LLM_PROVIDER=openai  # または 'gemini'
LLM_MODEL=gpt-4-turbo-preview
OPENAI_API_KEY=your_api_key
# または
# GEMINI_API_KEY=your_api_key
```

### 4. 初回認証

初回実行時、ブラウザが開いてGoogle認証を求められます。認証後、`token.json`が自動生成されます。

```bash
python main.py
```

## GitHub Actions設定

### Secretsの設定

GitHubリポジトリのSettings > Secrets and variables > Actionsで以下を設定：

- `GOOGLE_SHEETS_ID`: スプレッドシートID
- `GOOGLE_CREDENTIALS_JSON`: `credentials.json`の内容（JSON文字列）
- `OPENAI_API_KEY`または`GEMINI_API_KEY`: LLM APIキー
- `LLM_PROVIDER`: `openai`または`gemini`
- `LLM_MODEL`: 使用するモデル名

### 実行スケジュール

デフォルトで毎日午前9時（JST）に自動実行されます。`.github/workflows/daily_report.yml`の`cron`設定で変更可能です。

## 使用方法

### ローカル実行

```bash
python main.py
```

### GitHub Actionsでの実行

- 自動実行: 毎日指定時刻に自動実行
- 手動実行: Actionsタブから手動で実行可能

## レポート形式

生成されるレポートには以下が含まれます：

1. **エグゼクティブサマリー**: 営業状況の概要
2. **数値のハイライト**: 達成率、GAP、トレンド
3. **懸念点とリスク**: 問題点の特定
4. **ツッコミポイント**: 社長が確認すべき項目
5. **改善提案**: 具体的なアクションアイテム
6. **次のステップ**: 今後のフォローアップ

レポートは`reports/`ディレクトリにMarkdown形式で保存されます。

## ファイル構成

```
sales/
├── main.py                 # メイン実行スクリプト
├── config.py               # 設定管理
├── google_sheets_reader.py # Google Sheets API連携
├── analyzer.py             # データ分析
├── report_generator.py     # LLMレポート生成
├── requirements.txt        # 依存関係
├── .env                    # 環境変数（.gitignoreに追加）
├── credentials.json        # Google認証情報（.gitignoreに追加）
├── token.json              # Google認証トークン（.gitignoreに追加）
├── reports/                # 生成されたレポート
└── .github/
    └── workflows/
        └── daily_report.yml # GitHub Actionsワークフロー
```

## トラブルシューティング

### 認証エラー

- `credentials.json`が正しく配置されているか確認
- Google Sheets APIが有効化されているか確認
- スプレッドシートへのアクセス権限を確認

### APIキーエラー

- `.env`ファイルに正しく設定されているか確認
- APIキーが有効か確認
- 使用量制限に達していないか確認

### データ取得エラー

- スプレッドシートIDが正しいか確認
- シート名が変更されていないか確認
- インターネット接続を確認

## ライセンス

このプロジェクトはMITライセンスの下で公開されています。

