# Markdown to HTML Converter

Markdown ファイルを、ブラウザでそのまま開ける HTML ページに変換するコマンドラインプログラムです。
変換そのものは [Markdown](https://pypi.org/project/Markdown/) ライブラリに任せています。
Recursion「Developing Applications」第 4 章のプロジェクトとして作成しました。

## 必要なもの

- Python 3（3.14 で動作確認）
- 外部ライブラリ（`requirements.txt` に記載）
  - Markdown … Markdown から HTML への変換
  - Pygments … コードブロックの色付け

## 準備

このプロジェクト専用の仮想環境を作り、その中にライブラリを入れます。

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

- Windows では `source .venv/bin/activate` の代わりに `.venv\Scripts\activate` を使います。
- 作業を終えるときは `deactivate` で仮想環境から抜けます。
- 次回からは `source .venv/bin/activate` だけで使えます。

## 使い方

### 1 つのファイルを変換する

```
python3 md_to_html.py <input.md> <output.html>
```

たとえば次の `sample.md` を用意します。

```markdown
# はじめに

これは Markdown のテストです。
**大事な部分** はここです。

## 次のステップ

普通の段落をもう 1 つ書きます。
```

変換すると `sample.html` ができます（`<style>` の中身は長いので省略しています）。

```
$ python3 md_to_html.py sample.md sample.html
$ cat sample.html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>sample</title>
<style>
（省略）
</style>
</head>
<body>
<h1>はじめに</h1>
<p>これは Markdown のテストです。
<strong>大事な部分</strong> はここです。</p>
<h2>次のステップ</h2>
<p>普通の段落をもう 1 つ書きます。</p>
</body>
</html>
```

`sample.html` をブラウザで開くと、見出しや太字が反映された見た目で表示されます。

### フォルダの中をまとめて変換する

最初の引数にフォルダを渡すと、その中の全ての `.md` を変換して、2 番目の引数のフォルダに書き出します。

```
python3 md_to_html.py <input_dir> <output_dir>
```

```
$ ls docs
a.md  b.md  notes.txt
$ python3 md_to_html.py docs out
docs/a.md → out/a.html
docs/b.md → out/b.html
```

- 変換するのは `input_dir` の直下にある `.md` だけです。サブフォルダの中や、`.md` 以外のファイルは対象になりません。
- ファイル名の順に変換し、`a.md` は `a.html` という名前で書き出します。
- `output_dir` が無ければ作ります。`input_dir` と同じフォルダを指定すると、`.md` の隣に `.html` ができます。
- 途中で読めないファイルがあると、そこで止まります（それより前のファイルは変換済みです）。
- `input_dir` に `.md` が 1 つも無いときは、何も作らずエラーにします。

## 出力される HTML

- `<html>` `<head>` `<body>` を備えた 1 つの完全なページとして書き出します。
- ページのタイトルは、入力ファイルの名前（`sample.md` なら `sample`）です。
- 見出しの色や文字のフォントなどを決める CSS を、`<head>` の `<style>` に埋め込みます。別のファイルは要りません。
- 入力の Markdown も出力の HTML も、文字コードは UTF-8 です。

### 表とコードブロック

ライブラリの拡張機能を有効にしているので、基本の記法に加えて表とコードブロックも変換できます。

````markdown
| 名前 | 点数 |
| ---- | ---- |
| 太郎 | 80   |

```python
def greet(name):
    return f"Hello, {name}!"
```
````

コードブロックは、上の `python` のように言語名を書くと色が付きます。言語名を書かなかったブロックは、色を付けずそのまま表示します。

## うまくいかないとき

使い方を間違えると、原因を表示して終了します（終了コード 1）。

```
$ python3 md_to_html.py sample.md
使い方:
  python3 md_to_html.py <input.md> <output.html>
      1 つの Markdown ファイルを HTML に変換する
  python3 md_to_html.py <input_dir> <output_dir>
      input_dir の中の全ての .md を変換して output_dir に書き出す

$ python3 md_to_html.py missing.md out.html
ファイルまたはフォルダが見つかりません: missing.md

$ python3 md_to_html.py sample.md sample.md
入力と出力に同じファイルは指定できません: sample.md
```

`ModuleNotFoundError: No module named 'markdown'` と出るときは、仮想環境が有効になっていません。「準備」の `source .venv/bin/activate` を実行してください。

## 自前実装との比較

ライブラリを使わずに書いた簡易版 `simple_md_to_html.py` も入れています。対応しているのは見出し・太字・段落だけです。

```
python3 simple_md_to_html.py <input.md> <output.html>
```

上の `sample.md` のように見出しと太字だけの文書なら、ライブラリ版の `<body>` の中身と同じ HTML になります。
ところが、リストやリンクが入ると差が出ます。

```markdown
# 買い物メモ

**今日中** に買うもの:

- りんご
- みかん

詳しくは [お店のページ](https://example.com) を見る。
```

| 記法   | 自前の簡易版                                           | ライブラリ版                                                  |
| ------ | ------------------------------------------------------ | ------------------------------------------------------------- |
| 見出し | `<h1>買い物メモ</h1>`                                  | `<h1>買い物メモ</h1>`                                         |
| 太字   | `<strong>今日中</strong>`                              | `<strong>今日中</strong>`                                     |
| リスト | `<p>- りんご`<br>`- みかん</p>`（ただの段落になる）    | `<ul>`<br>`<li>りんご</li>`<br>`<li>みかん</li>`<br>`</ul>`   |
| リンク | `[お店のページ](https://example.com)`（記号がそのまま） | `<a href="https://example.com">お店のページ</a>`              |

簡易版は見出しと太字だけで約 60 行あります。リスト・リンク・表・コードブロックなどにも対応していくと、記法ごとに規則を足し続けることになります。
ライブラリ版でその変換にあたるのは `markdown.markdown(...)` の呼び出し 1 つで、残りはページの組み立てやエラーの処理です。

なお、簡易版は比較のためのものなので、完全なページにはせず変換結果だけを書き出します。存在しないファイルを渡したときの案内などもありません。

## テスト

仮想環境を有効にした状態で実行します。

```
python3 -m unittest
```
