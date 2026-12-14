"""markdown ライブラリを使わずに書いた簡易版。対応するのは見出し・太字・段落だけ。

md_to_html.py（ライブラリ版）と比べるためのもので、リストや表などは変換できない。
"""

import re
import sys

USAGE = "使い方: python3 simple_md_to_html.py <input.md> <output.html>"

HEADING = re.compile(r"(#{1,6}) +(.+)")
# .+? と最短一致にしないと、1 行に太字が 2 つあるとき最初の ** から最後の ** までが 1 つになる
BOLD = re.compile(r"\*\*(.+?)\*\*")


def convert_inline(text):
    return BOLD.sub(r"<strong>\1</strong>", text)


def convert(text):
    blocks = []
    # 段落は複数行にまたがるので、空行か見出しが来るまで行をためてから 1 つの <p> にする
    paragraph_lines = []

    def close_paragraph():
        if paragraph_lines:
            paragraph = "\n".join(paragraph_lines)
            blocks.append(f"<p>{convert_inline(paragraph)}</p>")
            paragraph_lines.clear()

    for line in text.splitlines():
        heading = HEADING.fullmatch(line)
        if heading:
            close_paragraph()
            level = len(heading.group(1))
            blocks.append(f"<h{level}>{convert_inline(heading.group(2))}</h{level}>")
        elif line.strip() == "":
            close_paragraph()
        else:
            paragraph_lines.append(line)
    close_paragraph()

    return "\n".join(blocks)


def main(argv):
    if len(argv) != 3:
        print(USAGE, file=sys.stderr)
        return 1

    with open(argv[1], encoding="utf-8") as file:
        text = file.read()

    with open(argv[2], "w", encoding="utf-8") as file:
        file.write(convert(text) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
