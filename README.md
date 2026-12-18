# 株式会社Lanespire コーポレートウェブサイト

## 概要

株式会社Lanespireの公式コーポレートウェブサイトです。SvelteKitを使用して構築された高性能なWebアプリケーションで、サイバーパンク風のデザインとThree.jsによる3Dエフェクトが特徴です。

## 🚀 技術スタック

- **フレームワーク**: SvelteKit
- **言語**: TypeScript
- **スタイリング**: CSS Variables + Custom CSS
- **3Dグラフィックス**: Three.js
- **アニメーション**: GSAP (GreenSock Animation Platform)
- **フォーム**: Cloudflare Email Service
- **デプロイ**: Cloudflare Workers + Static Assets (SSG)

## 🎨 デザイン特徴

- **サイバーパンクテーマ**: ダークネイビーベースにシアン・マゼンタのアクセント
- **マテリアルデザイン**: 洗練されたUI/UXコンポーネント
- **レスポンシブデザイン**: モバイルファースト設計
- **Three.js背景**: 幾何学パーティクルとワイヤーフレームオブジェクト
- **スクロールアニメーション**: GSAP ScrollTriggerによる滑らかなアニメーション

## 📁 プロジェクト構造

```
lanespire-sveltekit/
├── src/
│   ├── lib/
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   └── Header.svelte          # ナビゲーションヘッダー
│   │   │   └── sections/
│   │   │       ├── Hero.svelte            # ヒーローセクション
│   │   │       ├── About.svelte           # 企業紹介セクション
│   │   │       ├── Services.svelte        # サービス紹介セクション
│   │   │       ├── Philosophy.svelte      # 企業哲学セクション
│   │   │       └── Contact.svelte         # お問い合わせセクション
│   │   ├── stores/
│   │   │   └── navigation.ts              # ナビゲーション状態管理
│   │   ├── styles/
│   │   │   └── global.css                 # グローバルスタイル
│   │   ├── types/
│   │   │   └── global.ts                  # TypeScript型定義
│   │   └── utils/
│   │       ├── animations.ts              # GSAPアニメーションユーティリティ
│   │       └── three-utils.ts             # Three.jsユーティリティ
│   ├── routes/
│   │   ├── +layout.svelte                 # メインレイアウト
│   │   ├── +layout.ts                     # プリレンダリング設定
│   │   └── +page.svelte                   # メインページ
│   └── app.html                           # HTMLテンプレート
├── static/
│   ├── icon_innovation.png                # 革新性アイコン
│   ├── icon_efficiency.png                # 効率性アイコン
│   ├── icon_collaboration.png             # 協働性アイコン
│   └── images/                            # その他の画像素材
├── svelte.config.js                       # SvelteKit設定
├── vite.config.ts                         # Vite設定
├── package.json                           # 依存関係
└── README.md                              # このファイル
```

## 🛠️ 開発環境のセットアップ

### 前提条件

- Node.js 22.0.0 以上
- npm または pnpm

### インストール

```bash
# リポジトリをクローン
git clone https://github.com/your-org/corporate.git
cd corporate

# 依存関係をインストール
npm install
# または
pnpm install
```

### 開発サーバーの起動

```bash
# 開発サーバーを起動
npm run dev

# または開発サーバーを起動してブラウザで開く
npm run dev -- --open
```

### ビルド

```bash
# 本番用ビルド
npm run build

# ビルド結果をプレビュー
npm run preview
```

## 📝 コンテンツ管理

### 企業情報の更新

企業情報は各コンポーネント内で直接管理されています：

- **基本情報**: `src/lib/components/sections/Contact.svelte`
- **サービス内容**: `src/lib/components/sections/Services.svelte`
- **企業価値観**: `src/lib/components/sections/About.svelte`
- **企業哲学**: `src/lib/components/sections/Philosophy.svelte`

### 画像の追加・更新

1. 画像ファイルを `static/` ディレクトリに配置
2. コンポーネント内で `/filename.ext` として参照

## 📧 お問い合わせフォーム

本番の3つのフォームは Worker が受け付け、Cloudflare Email Service の送信元 `website@notify.lanespire.com` から `info@lanespire.com` に通知します。受信は Google Workspace で行います。新しい問い合わせは Netlify Forms に保存されません。移行中に旧サイトへ届いた分は Netlify でも確認してください。

## 🚀 デプロイ

### Cloudflare Workers（本番）

Node 22 以上と Wrangler 4.142.0 で確認。作業ディレクトリで `wrangler whoami` のアカウントが Lanespire であることを確認する。既存の法人プロファイルを使う場合は `wrangler auth activate lanespire` でこのディレクトリに紐付ける。

```sh
npm ci
npm test
wrangler deploy --env production --dry-run
wrangler dev --local
```

Wrangler が Cloudflare 用のプライバシー表記で静的サイトをビルドする。ローカルと検証版では `/`、`/?preview=mvp`、`/?preview=launch-lp` を確認できる。問い合わせは実送信せず 503 を返す。公開承認後に `wrangler deploy --env=""` で検証版を公開する。デモと営業資料は公開版で既存の Worker に接続する。ローカル単体では接続できない。公開版で実在する資料URLを開くと閲覧は計測対象になる。

### 自動デプロイ

Cloudflare Workers Builds で GitHub の `master` に接続する。プロダクション以外のブランチの自動デプロイは無効にする。

- ルートディレクトリはリポジトリ直下
- ビルドコマンドは `npm test && npm run check`
- デプロイコマンドは `npx wrangler@4.142.0 deploy --env production`

Wrangler のカスタムビルドが `npm run build` を実行する。手動で更新する場合も同じデプロイコマンドを使う。反映後は Workers Builds の対象コミットとデプロイ結果、トップ、www、両 LP、名刺、デモ、資料を確認する。フォームの実送信は受信先に通知される。

本番の4ホストは Cloudflare DNS のプロキシを有効にし、`wrangler.jsonc` の Workers Routes で全パスを処理する。Worker は静的ファイルを ASSETS から配信し、デモと営業資料にはサービスバインディングを使う。メールと security 関連のレコードは別に管理する。

Web の DNS はルートの A を `192.0.2.1`、www と両 LP の CNAME をルートに設定する。いずれもプロキシを有効にする。これは [Cloudflare が案内するオリジンサーバー不要の設定](https://developers.cloudflare.com/fundamentals/manage-domains/redirect-domain/) で、DNS のみへ変更するとサイトに接続できなくなる。

問題があれば `wrangler deployments list --env production` で正常版を特定し、`wrangler rollback <version-id> --env production` で切り戻す。次の自動デプロイに備えて原因となった変更を Git 側でも修正する。

## 📞 サポート

技術的な質問やサポートが必要な場合：

**株式会社Lanespire**  
〒104-0061 東京都中央区銀座１丁目１２番４号Ｎ＆ＥＢＬＤ．６Ｆ

## CI（ローカル）

PR / push では GitHub Actions の CI は自動実行しません（`workflow_dispatch` のみ）。
push 前は husky pre-push の `ci:local` を回してください。重い e2e は含めません。

### アクセス解析

本番 Worker の POSTHOG_PROJECT_KEY には PostHog の公開用プロジェクトキーだけを設定する。管理用キーは使わない。未設定時は GA4 だけが動く。サイト別の集計には business と $host を使う。問い合わせ内容、URL の引数、エラー本文は送らない。
