"""Recognise GitHub alert markers without changing literal code or ordinary quotes."""
import re
from markdown_it.token import Token

MARKER = re.compile(r"\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*", re.IGNORECASE)


def alerts_plugin(md):
    def alerts(state):
        tokens = state.tokens
        # Work backwards so inserting titles never invalidates an earlier index.
        for i in range(len(tokens) - 1, -1, -1):
            opening = tokens[i]
            # GitHub alerts are top-level blockquotes, not nested containers.
            if opening.type != "blockquote_open" or opening.level != 0:
                continue
            if i + 3 >= len(tokens) or tokens[i + 1].type != "paragraph_open" or tokens[i + 2].type != "inline":
                continue
            inline = tokens[i + 2]
            first, separator, rest = inline.content.partition("\n")
            match = MARKER.fullmatch(first)
            if not match:
                continue
            kind = match[1].lower()
            closing = next(j for j in range(i + 1, len(tokens))
                           if tokens[j].type == "blockquote_close" and tokens[j].level == opening.level)
            opening.tag = tokens[closing].tag = "div"
            opening.attrSet("class", f"markdown-alert markdown-alert-{kind}")
            title_open = Token("paragraph_open", "p", 1)
            title_open.attrSet("class", "markdown-alert-title")
            title = Token("inline", "", 0)
            title.content = kind.capitalize()
            title.children = []
            title_close = Token("paragraph_close", "p", -1)
            if separator and rest.strip():
                inline.content = rest
            else:
                # Remove the marker paragraph completely, including its empty line.
                del tokens[i + 1:i + 4]
            tokens[i + 1:i + 1] = [title_open, title, title_close]

    # Remove markers before inline parsing (links, math, emphasis, footnotes).
    md.core.ruler.before("inline", "github_alerts", alerts)
