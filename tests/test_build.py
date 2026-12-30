import sys, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build as b

class TestHelpers(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(b.slugify("Shell Scripting!"), "shell-scripting")
        self.assertEqual(b.slugify("  AWS  EKS "), "aws-eks")

    def test_frontmatter(self):
        meta, body = b.parse_frontmatter(
            "---\ntitle: Hello\ndraft: true\ncategories: [Linux, AWS]\ntags: [chmod]\ncover:\n---\nBody")
        self.assertEqual(meta["title"], "Hello")
        self.assertIs(meta["draft"], True)
        self.assertEqual(meta["categories"], ["Linux", "AWS"])
        self.assertEqual(meta["cover"], "")
        self.assertEqual(body, "Body")

    def test_reading_time(self):
        self.assertEqual(b.reading_time("word " * 400), 2)
        self.assertEqual(b.reading_time("short"), 1)

    def test_draft_and_future_filtering(self):
        today = date(2026, 12, 22)
        draft = {"draft": True, "date_obj": date(2026, 12, 1)}
        future = {"draft": False, "date_obj": date(2027, 1, 1)}
        live = {"draft": False, "date_obj": date(2026, 12, 1)}
        self.assertFalse(b.is_visible(draft, False, today))
        self.assertTrue(b.is_visible(draft, True, today))
        self.assertFalse(b.is_visible(future, False, today))
        self.assertTrue(b.is_visible(live, False, today))

    def test_auto_cover(self):
        svg = b.auto_cover_svg("Linux File Permissions Explained Simply", "Linux")
        self.assertIn("<svg", svg)
        self.assertIn("LINUX", svg)
        self.assertIn("AVIDFLICK", svg)
        self.assertIn("Permissions", svg)

    def test_search_index(self):
        idx = b.search_index([{"title": "T", "excerpt": "E", "categories": ["Linux"],
                               "tags": ["chmod"], "url": "/blog/t/", "date": "2026-12-01"}])
        self.assertEqual(idx[0]["tags"], ["chmod"])
        self.assertEqual(idx[0]["url"], "/blog/t/")

    def test_markdown(self):
        html, headings = b.markdown_to_html(
            "## Hello World\n\nText with **bold** and `code`.\n\n```bash\nls -la\n```\n\n"
            "> [!TIP]\n> Be careful.\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n")
        self.assertIn('<h2 id="hello-world">', html)
        self.assertEqual(headings[0][1], "hello-world")
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("copy-btn", html)
        self.assertIn("callout-tip", html)
        self.assertIn("<table>", html)

    def test_youtube(self):
        self.assertEqual(b.youtube_video_id(""), "")
        self.assertEqual(b.youtube_video_id("https://www.youtube.com/watch?v=aqz-KE-bpKQ"), "aqz-KE-bpKQ")
        self.assertEqual(b.youtube_video_id("https://youtu.be/aqz-KE-bpKQ?si=x"), "aqz-KE-bpKQ")
        self.assertEqual(b.youtube_video_id("https://www.youtube.com/shorts/aqz-KE-bpKQ"), "aqz-KE-bpKQ")
        self.assertEqual(b.youtube_embed({"title": "T", "youtube_url": ""}), "")
        self.assertIn("video-facade", b.youtube_embed(
            {"title": "T", "youtube_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ"}))
        self.assertEqual(b.insert_after_intro("<p>Intro</p><p>Body</p>", "VIDEO"),
                         "<p>Intro</p>VIDEO<p>Body</p>")
        self.assertEqual(b.insert_after_intro("<p>Intro</p>", ""), "<p>Intro</p>")

    def test_public_post_guardrail(self):
        today = date(2026, 12, 23)
        ok = {"filename": "a.md", "draft": False, "date_obj": date(2026, 12, 20)}
        draft = {"filename": "b.md", "draft": True, "date_obj": date(2026, 12, 20)}
        future = {"filename": "c.md", "draft": False, "date_obj": date(2027, 1, 1)}
        self.assertEqual(b.public_post_problems([ok], today), [])
        self.assertEqual(len(b.public_post_problems([draft, future], today)), 2)

    def test_bundle(self):
        posts = [{"slug": "sample-linux-fundamentals", "title": "Linux", "url": "/blog/sample-linux-fundamentals/",
                  "excerpt": "x" * 40, "filename": "a.md", "categories": ["Linux"], "tags": [],
                  "date_obj": date(2026, 12, 20), "body": "Intro [missing](/blog/nope/) ![](img.png)",
                  "youtube_url": "not-a-url"}]
        self.assertIn("# AVIDFLICK", b.llms_txt(posts))
        problems = b.content_problems(posts)
        self.assertTrue(any("youtube_url" in x for x in problems))
        self.assertTrue(any("alt text" in x for x in problems))
        self.assertTrue(any("missing post" in x for x in problems))
        good = [{**posts[0], "body": "Clean body.", "youtube_url": ""}]
        self.assertEqual(b.content_problems(good), [])

    def test_category_index(self):
        posts = [
            {"slug": "b", "title": "Second", "categories": ["Linux"], "order": "2", "date_obj": date(2026, 12, 19)},
            {"slug": "a", "title": "First", "categories": ["Linux"], "order": "1", "date_obj": date(2026, 12, 20)},
            {"slug": "c", "title": "AWS", "categories": ["AWS"], "date_obj": date(2026, 12, 18)}]
        cat, ordered = b.category_index(posts[0], posts)
        self.assertEqual(cat, "Linux")
        self.assertEqual([q["slug"] for q in ordered], ["a", "b"])

    def test_tech_news_taxonomy(self):
        base = {"slug": "news-one", "title": "News", "url": "/blog/news-one/",
                "excerpt": "x" * 40, "filename": "news.md", "tags": [],
                "date_obj": date(2026, 12, 30), "body": "Clean body.",
                "youtube_url": "", "featured": False}
        general = {**base, "categories": ["Tech News"], "type": "news"}
        tool = {**base, "slug": "aws-news", "filename": "aws.md",
                "categories": ["AWS"], "type": "news"}
        roundup = {**base, "slug": "roundup", "filename": "roundup.md",
                   "categories": ["Tech News"], "type": "roundup"}
        self.assertEqual(b.content_problems([general, tool, roundup]), [])
        bad = {**base, "categories": ["AWS"], "type": "roundup",
               "youtube_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
               "featured": True}
        problems = b.content_problems([bad])
        self.assertTrue(any("roundup posts must use" in x for x in problems))
        self.assertTrue(any("carousel only" in x for x in problems))
        self.assertTrue(any("cannot be featured" in x for x in problems))
        self.assertEqual(b.category_url("Tech News"), "/tech-news/")
        self.assertIn("badge-news", b.card({**general, "author": "Jagan",
                                           "date": "2026-12-30", "minutes": 3}))

    def test_category_index_excludes_news(self):
        posts = [
            {"slug": "learn", "title": "Learn", "categories": ["AWS"],
             "type": "tutorial", "order": "1", "date_obj": date(2026, 12, 20)},
            {"slug": "update", "title": "Update", "categories": ["AWS"],
             "type": "news", "date_obj": date(2026, 12, 30)}]
        cat, ordered = b.category_index(posts[0], posts)
        self.assertEqual(cat, "AWS")
        self.assertEqual([q["slug"] for q in ordered], ["learn"])

    def test_article_open_graph(self):
        html = b.render("Title", "Description", "/blog/example/", "<p>Body</p>",
                        og_type="article", og_image="/assets/covers/example.svg")
        self.assertIn('<meta property="og:type" content="article">', html)
        self.assertIn('content="https://avidflick.com/assets/covers/example.svg"', html)

    def test_x_post_card(self):
        html, _ = b.markdown_to_html(
            "> [!XPOST] Addy Osmani (@addyosmani) · 29 Dec 2026\n"
            "> “I want to say that we're sorry.”\n>\n> “People have every right to be upset.”")
        self.assertIn('class="x-post-card"', html)
        self.assertIn("Addy Osmani", html)
        self.assertEqual(html.count("<blockquote>"), 2)

    def test_practice_sections(self):
        md = ("> [!CHALLENGE] Fix it (Easy)\n> Scenario.\n"
              "> [!HINT] A hint.\n> [!SOLUTION] The fix.\n\n"
              "> [!QUIZ] Pick one?\n> - A) One\n> - B) Two\n"
              "> [!ANSWER] B — because.\n")
        html, _ = b.markdown_to_html(md)
        self.assertIn("practice-challenge", html)
        self.assertIn("practice-quiz", html)
        self.assertEqual(html.count("<details"), 3)
        self.assertIn("quiz-options", html)

if __name__ == "__main__":
    unittest.main()
