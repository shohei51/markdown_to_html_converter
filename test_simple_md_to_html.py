import unittest
from pathlib import Path

from test_md_to_html import SAMPLE_BODY, SAMPLE_MD, MdToHtmlTestCase


class SimpleMdToHtmlTest(MdToHtmlTestCase):
    SCRIPT = Path(__file__).parent / "simple_md_to_html.py"

    def test_converts_sample_to_same_html_as_library(self):
        self.assertEqual(self.convert(SAMPLE_MD), SAMPLE_BODY + "\n")

    def test_converts_every_heading_level(self):
        html = self.convert("# 一\n## 二\n### 三\n#### 四\n##### 五\n###### 六\n")

        self.assertEqual(
            html,
            "<h1>一</h1>\n<h2>二</h2>\n<h3>三</h3>\n<h4>四</h4>\n<h5>五</h5>\n<h6>六</h6>\n",
        )

    def test_heading_ends_paragraph_without_blank_line(self):
        html = self.convert("前の文\n# 見出し\n後の文\n")

        self.assertEqual(html, "<p>前の文</p>\n<h1>見出し</h1>\n<p>後の文</p>\n")

    def test_converts_each_bold_part_separately(self):
        html = self.convert("**一つ目** と **二つ目**\n")

        self.assertEqual(html, "<p><strong>一つ目</strong> と <strong>二つ目</strong></p>\n")

    def test_converts_bold_inside_heading(self):
        html = self.convert("# **大事** な見出し\n")

        self.assertEqual(html, "<h1><strong>大事</strong> な見出し</h1>\n")

    def test_leaves_unsupported_syntax_as_plain_text(self):
        # 見出しと太字以外（ここではリスト）は変換できず、そのまま段落になる
        html = self.convert("- りんご\n- みかん\n")

        self.assertEqual(html, "<p>- りんご\n- みかん</p>\n")

    def test_shows_usage_when_arguments_are_missing(self):
        stderr = self.run_error("page.md")

        self.assertIn("simple_md_to_html.py <input.md> <output.html>", stderr)


if __name__ == "__main__":
    unittest.main()
