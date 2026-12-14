import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MD_TO_HTML_PY = Path(__file__).parent / "md_to_html.py"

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
            [sys.executable, str(MD_TO_HTML_PY), *args],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
            cwd=self.workdir,
            timeout=10,
        )

    def run_ok(self, *args):
        result = self.run_command(*args)
        if result.returncode != 0:
            raise AssertionError(f"md_to_html.py が異常終了しました:\n{result.stderr}")
        return result


class ConvertFileTest(MdToHtmlTestCase):
    def test_writes_converted_html_to_output_file(self):
        self.write("sample.md", SAMPLE_MD)

        self.run_ok("sample.md", "sample.html")

        self.assertIn(SAMPLE_BODY, self.read("sample.html"))


if __name__ == "__main__":
    unittest.main()
