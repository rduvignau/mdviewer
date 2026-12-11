"""Expand GitHub emoji shortcodes in Markdown text."""
import json
from pathlib import Path
import re

SHORTCODES = json.loads(
    (Path(__file__).parent / "assets" / "emoji-shortcodes.json").read_text(encoding="utf-8")
)
SHORTCODE = re.compile(r":([a-z0-9_+-]+):")
LITERAL_TAG = re.compile(r"<(/?)(?:code|pre|kbd|samp|script|style)(?=[\s/>])", re.IGNORECASE)


def _replace_shortcode(match):
    return SHORTCODES.get(match[1], match[0])


def emoji_plugin(md):
    def expand_emoji(state):
        for token in state.tokens:
            if token.type != "inline":
                continue
            literal_depth = 0
            in_autolink = False
            for child in token.children or []:
                if child.markup in {"autolink", "linkify"}:
                    in_autolink = child.type == "link_open"
                elif child.type == "html_inline":
                    tag = LITERAL_TAG.match(child.content)
                    if tag:
                        literal_depth = max(0, literal_depth + (-1 if tag[1] else 1))
                elif child.type == "text" and not literal_depth and not in_autolink:
                    child.content = SHORTCODE.sub(_replace_shortcode, child.content)

    # Keep auto-linked URLs and escaped colons intact before text tokens are merged.
    md.core.ruler.after("linkify", "github_emoji", expand_emoji)
