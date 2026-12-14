import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SAMPLE_MD = """\
# はじめに

これは Markdown のテストです。
**大事な部分** はここです。

## 次のステップ

普通の段落をもう 1 つ書きます。
"""

SAMPLE_BODY = """\
<h1>はじめに</h1>
<p>これは Markdown のテストです。
<strong>大事な部分</strong> はここです。</p>
<h2>次のステップ</h2>
<p>普通の段落をもう 1 つ書きます。</p>"""


class MdToHtmlTestCase(unittest.TestCase):
    SCRIPT = Path(__file__).parent / "md_to_html.py"

    def setUp(self):
        # 相対パスで読み書きするので、テストごとに空のフォルダで動かす
        workdir = tempfile.TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.workdir = Path(workdir.name)

    def write(self, name, contents):
        path = self.workdir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

    def read(self, name):
        return (self.workdir / name).read_text(encoding="utf-8")

    def run_command(self, *args):
        # sys.executable で動かすので、markdown を入れた仮想環境の Python がそのまま使われる
        return subprocess.run(
            [sys.executable, str(self.SCRIPT), *args],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            cwd=self.workdir,
            timeout=10,
        )

    def run_ok(self, *args):
        result = self.run_command(*args)
        if result.returncode != 0:
            raise AssertionError(f"{self.SCRIPT.name} が異常終了しました:\n{result.stderr}")
        return result

    def run_error(self, *args):
        """失敗するはずのコマンドを動かし、標準エラーの内容を返す。"""
        result = self.run_command(*args)
        self.assertEqual(result.returncode, 1)
        # 利用者に見せるのは原因の説明であって、Python のエラー表示ではない
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def exists(self, name):
        return (self.workdir / name).exists()

    def names_in(self, folder):
        return sorted(path.name for path in (self.workdir / folder).iterdir())

    def convert(self, markdown_text):
        """markdown_text を 1 つのファイルとして変換し、出力された HTML を返す。"""
        self.write("page.md", markdown_text)
        self.run_ok("page.md", "page.html")
        return self.read("page.html")

    def assert_in_order(self, text, *parts):
        """parts が全て text に含まれ、かつこの順番で現れることを確かめる。"""
        position = 0
        for part in parts:
            found = text.find(part, position)
            if found == -1:
                self.fail(f"{part!r} が期待した位置にありません:\n{text}")
            position = found + len(part)

    def style_of(self, html):
        start = html.index("<style>") + len("<style>")
        return html[start : html.index("</style>")]


class ConvertFileTest(MdToHtmlTestCase):
    def test_writes_converted_html_to_output_file(self):
        self.write("sample.md", SAMPLE_MD)

        self.run_ok("sample.md", "sample.html")

        self.assertIn(SAMPLE_BODY, self.read("sample.html"))


class ByteOrderMarkTest(MdToHtmlTestCase):
    def test_converts_heading_at_start_of_file_saved_with_bom(self):
        # Windows のメモ帳などは、UTF-8 のファイルの先頭に目に見えない印（BOM）を付けて保存する
        (self.workdir / "bom.md").write_bytes(b"\xef\xbb\xbf" + "# 見出し\n".encode("utf-8"))

        self.run_ok("bom.md", "bom.html")

        self.assertIn("<h1>見出し</h1>", self.read("bom.html"))


class PageTest(MdToHtmlTestCase):
    def test_wraps_converted_body_in_complete_html_page(self):
        html = self.convert(SAMPLE_MD)

        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assert_in_order(
            html, "<html", "<head>", "</head>", "<body>", SAMPLE_BODY, "</body>", "</html>"
        )

    def test_declares_utf8_in_head(self):
        html = self.convert(SAMPLE_MD)

        self.assert_in_order(html, "<head>", '<meta charset="utf-8">', "</head>")

    def test_uses_file_name_as_title(self):
        self.write("sample.md", SAMPLE_MD)

        self.run_ok("sample.md", "sample.html")

        self.assert_in_order(self.read("sample.html"), "<head>", "<title>sample</title>", "</head>")

    def test_escapes_special_characters_in_title(self):
        self.write("q&a.md", SAMPLE_MD)

        self.run_ok("q&a.md", "out.html")

        self.assertIn("<title>q&amp;a</title>", self.read("out.html"))

    def test_puts_font_and_color_styles_in_head(self):
        html = self.convert(SAMPLE_MD)

        self.assert_in_order(html, "<head>", "<style>", "</style>", "</head>")
        self.assertIn("font-family", self.style_of(html))
        self.assertIn("color", self.style_of(html))


class ExtensionTest(MdToHtmlTestCase):
    def test_converts_table(self):
        html = self.convert("| 名前 | 点数 |\n| ---- | ---- |\n| 太郎 | 80 |\n")

        self.assert_in_order(html, "<table>", "<th>名前</th>", "<td>太郎</td>", "</table>")

    def test_highlights_code_block_with_language(self):
        html = self.convert('```python\nprint("hi")\n```\n')

        self.assertIn('<span class="nb">print</span>', html)

    def test_includes_colors_for_highlighted_code(self):
        # 色付け用のクラスが付いても、対応する CSS が無ければ見た目は変わらない
        html = self.convert('```python\nprint("hi")\n```\n')

        self.assertIn(".codehilite .nb", self.style_of(html))

    def test_keeps_code_block_without_language_as_plain_text(self):
        html = self.convert("```\nimport os\n```\n")

        self.assertIn("<code>import os\n</code>", html)


class ConvertFolderTest(MdToHtmlTestCase):
    def test_converts_every_markdown_file_in_folder(self):
        self.write("docs/a.md", "# A")
        self.write("docs/b.md", "# B")
        self.write("docs/notes.txt", "# メモ")

        self.run_ok("docs", "out")

        self.assertEqual(self.names_in("out"), ["a.html", "b.html"])
        self.assert_in_order(self.read("out/a.html"), "<!DOCTYPE html>", "<h1>A</h1>")
        self.assert_in_order(self.read("out/b.html"), "<!DOCTYPE html>", "<h1>B</h1>")

    def test_reports_converted_files_in_name_order(self):
        self.write("docs/b.md", "# B")
        self.write("docs/a.md", "# A")

        result = self.run_ok("docs", "out")

        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assert_in_order(lines[0], "a.md", "a.html")
        self.assert_in_order(lines[1], "b.md", "b.html")

    def test_creates_nested_output_folder(self):
        self.write("docs/a.md", "# A")

        self.run_ok("docs", "build/html")

        self.assertTrue(self.exists("build/html/a.html"))

    def test_can_write_next_to_markdown_files(self):
        self.write("docs/a.md", "# A")

        self.run_ok("docs", "docs")

        self.assertIn("<h1>A</h1>", self.read("docs/a.html"))
        self.assertEqual(self.read("docs/a.md"), "# A")

    def test_ignores_markdown_files_in_subfolders(self):
        self.write("docs/a.md", "# A")
        self.write("docs/sub/c.md", "# C")

        self.run_ok("docs", "out")

        self.assertEqual(self.names_in("out"), ["a.html"])

    def test_reports_folder_without_markdown_files(self):
        self.write("docs/notes.txt", "# メモ")

        stderr = self.run_error("docs", "out")

        self.assertIn("docs", stderr)
        self.assertFalse(self.exists("out"))

    def test_names_file_that_could_not_be_read(self):
        self.write("docs/a.md", "# A")
        (self.workdir / "docs" / "b.md").write_bytes("こんにちは".encode("shift_jis"))

        stderr = self.run_error("docs", "out")

        self.assertIn("b.md", stderr)


class ValidationTest(MdToHtmlTestCase):
    USAGE = "md_to_html.py <input.md> <output.html>"

    def test_shows_usage_when_arguments_are_missing(self):
        self.write("sample.md", SAMPLE_MD)

        for args in [(), ("sample.md",)]:
            with self.subTest(args=args):
                self.assertIn(self.USAGE, self.run_error(*args))

    def test_shows_usage_when_arguments_are_too_many(self):
        self.write("sample.md", SAMPLE_MD)

        stderr = self.run_error("sample.md", "sample.html", "extra.html")

        self.assertIn(self.USAGE, stderr)
        self.assertFalse(self.exists("sample.html"))

    def test_reports_missing_input_file(self):
        stderr = self.run_error("missing.md", "out.html")

        self.assertIn("missing.md", stderr)
        self.assertFalse(self.exists("out.html"))

    def test_reports_missing_output_folder(self):
        self.write("sample.md", SAMPLE_MD)

        stderr = self.run_error("sample.md", "nowhere/sample.html")

        self.assertIn("nowhere", stderr)

    def test_reports_non_utf8_input(self):
        (self.workdir / "sjis.md").write_bytes("こんにちは".encode("shift_jis"))

        stderr = self.run_error("sjis.md", "out.html")

        self.assertIn("sjis.md", stderr)
        self.assertFalse(self.exists("out.html"))

    def test_refuses_to_overwrite_input_with_output(self):
        # 入力と出力に同じファイルを指定すると、元の Markdown が HTML で消えてしまう
        self.write("sample.md", SAMPLE_MD)

        self.run_error("sample.md", "./sample.md")

        self.assertEqual(self.read("sample.md"), SAMPLE_MD)

    def test_refuses_output_that_is_same_file_under_another_name(self):
        # ハードリンクは、名前が違っても中身は入力と同じ 1 つのファイル
        self.write("sample.md", SAMPLE_MD)
        os.link(self.workdir / "sample.md", self.workdir / "linked.md")

        self.run_error("sample.md", "linked.md")

        self.assertEqual(self.read("sample.md"), SAMPLE_MD)

    def test_refuses_output_that_differs_only_in_letter_case(self):
        self.write("sample.md", SAMPLE_MD)
        if not self.exists("SAMPLE.MD"):
            self.skipTest("大文字と小文字を区別するファイルシステムでは別のファイルになる")

        self.run_error("sample.md", "SAMPLE.MD")

        self.assertEqual(self.read("sample.md"), SAMPLE_MD)

    def test_reports_folder_given_as_output_file(self):
        self.write("sample.md", SAMPLE_MD)
        (self.workdir / "folder").mkdir()

        stderr = self.run_error("sample.md", "folder")

        self.assertIn("folder", stderr)


if __name__ == "__main__":
    unittest.main()
