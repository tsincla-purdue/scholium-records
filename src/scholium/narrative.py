"""Render CommonMark with active HTML and embedded images disabled."""

from markdown_it import MarkdownIt

markdown = MarkdownIt("commonmark", {"html": False}).disable("image")


def narrative_html(source, *, heading_offset=0):
    tokens = markdown.parse(source)
    for token in tokens:
        if token.type in {"heading_open", "heading_close"}:
            token.tag = f"h{min(6, int(token.tag[1:]) + heading_offset)}"
    return markdown.renderer.render(tokens, markdown.options, {}).rstrip()
