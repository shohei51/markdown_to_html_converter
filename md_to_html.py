import sys
from html import escape
from pathlib import Path

import markdown
from pygments.formatters import HtmlFormatter

USAGE = """\
使い方:
  python3 md_to_html.py <input.md> <output.html>
      1 つの Markdown ファイルを HTML に変換する
  python3 md_to_html.py <input_dir> <output_dir>
      input_dir の中の全ての .md を変換して output_dir に書き出す"""

# tables: 表 / fenced_code: ``` で囲んだコードブロック / codehilite: コードの色付け
EXTENSIONS = ["tables", "fenced_code", "codehilite"]
# codehilite は言語名のないコードブロックにも言語を推測して色を付けようとするが、
# 推測は外れることがあるので、言語名が書かれたブロックだけに色を付ける
EXTENSION_CONFIGS = {"codehilite": {"guess_lang": False}}

# charset の指定が無いと、ブラウザが文字コードを推測して日本語が文字化けすることがある
PAGE_TEMPLATE = """\
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
{style}</style>
</head>
<body>
{body}
</body>
</html>
"""

PAGE_STYLE = """\
body {
  max-width: 48rem;
  margin: 2rem auto;
  padding: 0 1rem;
  font-family: "Hiragino Sans", "Yu Gothic", "Noto Sans JP", sans-serif;
  line-height: 1.8;
  color: #333333;
}
h1, h2, h3, h4, h5, h6 {
  color: #1a4d7a;
  line-height: 1.4;
}
h1 { border-bottom: 2px solid #1a4d7a; padding-bottom: 0.2em; }
h2 { border-bottom: 1px solid #c5d3e0; padding-bottom: 0.2em; }
a { color: #0b6fb8; }
table { border-collapse: collapse; }
th, td { border: 1px solid #c5d3e0; padding: 0.4em 0.8em; }
th { background: #eef3f8; }
code { font-family: Menlo, Consolas, monospace; font-size: 0.9em; }
pre { padding: 1em; overflow-x: auto; background: #f8f8f8; }
blockquote { margin-left: 0; padding-left: 1em; border-left: 4px solid #c5d3e0; color: #666666; }
"""


class ConvertError(Exception):
    """利用者に原因を伝えて終了するためのエラー。"""


def build_page(title, body):
    # codehilite はコードの各部分にクラスを付けるだけなので、色そのものは Pygments の CSS で与える
    style = PAGE_STYLE + HtmlFormatter().get_style_defs(".codehilite") + "\n"
    return PAGE_TEMPLATE.format(title=escape(title), style=style, body=body)


def convert_file(input_path, output_path):
    try:
        # utf-8-sig は、Windows のメモ帳などがファイルの先頭に付ける BOM を読み飛ばす。
        # ただの utf-8 で読むと BOM が本文に残り、1 行目の見出しが見出しとして認識されない
        text = input_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ConvertError(f"UTF-8 のテキストファイルとして読めません: {input_path}") from None

    body = markdown.markdown(text, extensions=EXTENSIONS, extension_configs=EXTENSION_CONFIGS)
    output_path.write_text(build_page(input_path.stem, body), encoding="utf-8")


def convert_folder(input_dir, output_dir):
    markdown_paths = sorted(input_dir.glob("*.md"))
    if not markdown_paths:
        raise ConvertError(f".md ファイルがありません: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    for markdown_path in markdown_paths:
        output_path = output_dir / f"{markdown_path.stem}.html"
        convert_file(markdown_path, output_path)
        print(f"{markdown_path} → {output_path}")


def main(argv):
    if len(argv) != 3:
        print(USAGE, file=sys.stderr)
        return 1

    input_path, output_path = Path(argv[1]), Path(argv[2])
    try:
        if input_path.is_dir():
            convert_folder(input_path, output_path)
        elif output_path.exists() and output_path.samefile(input_path):
            # 同じファイルに書き出すと、元の Markdown が HTML で上書きされて失われる。
            # パスの綴りでは比べない。sample.md と SAMPLE.MD（大文字小文字を区別しない
            # macOS や Windows）のように、綴りが違っても同じファイルを指すことがあるため
            raise ConvertError(f"入力と出力に同じファイルは指定できません: {input_path}")
        else:
            convert_file(input_path, output_path)
    except ConvertError as error:
        print(error, file=sys.stderr)
        return 1
    except FileNotFoundError as error:
        print(f"ファイルまたはフォルダが見つかりません: {error.filename}", file=sys.stderr)
        return 1
    except OSError as error:
        # フォルダを指定した、権限がない、など。細かい原因は OS のメッセージで伝える
        print(
            f"ファイルを読み書きできません: {error.filename}（{error.strerror}）",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
