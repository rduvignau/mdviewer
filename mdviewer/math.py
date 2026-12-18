"""Math tokens are recognised by the Markdown parser, never inside code."""
from html import escape
from mdit_py_plugins.dollarmath import dollarmath_plugin


def _bracket_end(source, marker, start):
    while True:
        end = source.find(marker, start)
        if end < 0:
            return -1
        backslashes = 0
        before = end - 1
        while before >= 0 and source[before] == "\\":
            backslashes += 1
            before -= 1
        if backslashes % 2 == 0:
            return end
        start = end + len(marker)


def math_plugin(md):
    md.use(dollarmath_plugin, allow_space=False, allow_digits=False,
           allow_labels=False, allow_blank_lines=True)

    def inline_brackets(state, silent):
        start = state.pos
        opener = state.src[start:start + 2]
        if opener not in (r"\(", r"\["):
            return False
        closer = r"\)" if opener == r"\(" else r"\]"
        end = _bracket_end(state.src, closer, start + 2)
        if end < 0 or end + 2 > state.posMax:
            return False
        if not silent:
            token = state.push("math_inline", "math", 0)
            token.content = state.src[start + 2:end]
        state.pos = end + 2
        return True

    def block_brackets(state, start_line, end_line, silent):
        if state.sCount[start_line] - state.blkIndent >= 4:
            return False
        start = state.bMarks[start_line] + state.tShift[start_line]
        if not state.src.startswith(r"\[", start):
            return False
        # Require the closing delimiter to end its line. Respect container indentation.
        for line in range(start_line, end_line):
            if line > start_line and state.sCount[line] < state.blkIndent:
                return False
            end = state.eMarks[line]
            line_start = start + 2 if line == start_line else state.bMarks[line] + state.tShift[line]
            text = state.src[line_start:end]
            close = _bracket_end(text, r"\]", 0)
            if close < 0:
                continue
            if text[close + 2:].strip():
                return False
            if silent:
                return True
            token = state.push("math_block", "math", 0)
            token.block = True
            token.map = [start_line, line + 1]
            # getLines removes quote/list prefixes adjusted by parent rules.
            content = state.getLines(start_line, line + 1, state.blkIndent, False).strip()
            token.content = content[2:-2].strip()
            state.line = line + 1
            return True
        return False

    md.inline.ruler.before("escape", "math_brackets", inline_brackets)
    md.block.ruler.before("fence", "math_brackets", block_brackets, {"alt": ["paragraph"]})

    def inline_rule(self, tokens, idx, options, env):
        content = tokens[idx].content.strip()
        # GitHub's alternative inline delimiter: $`...`$.
        if content.startswith('`') and content.endswith('`') and len(content) >= 2:
            content = content[1:-1]
        return '<span class="math inline">' + escape(content) + '</span>'

    md.add_render_rule("math_inline", inline_rule)
    fence = md.renderer.rules['fence']

    def fence_rule(self, tokens, idx, options, env):
        token = tokens[idx]
        if token.info.strip().lower() == 'mermaid':
            return '<div class="reader-diagram"><pre><code>' + escape(token.content) + '</code></pre></div>\n'
        if token.info.strip().lower() == 'math':
            return '<div class="math block">' + escape(token.content.strip()) + '</div>\n'
        return fence(tokens, idx, options, env)

    md.add_render_rule('fence', fence_rule)
