#!/usr/bin/env python3
"""Convert CSCWD freeze markdown to IEEEtran conference LaTeX."""
from __future__ import annotations
import re
import sys
from pathlib import Path

SRC = Path("/workspace/fjsp-agv-cscwd/docs/paper-draft-cscwd-fjsp-agv-freeze.md")
OUT = Path("/workspace/fjsp-agv-cscwd/docs/ieee-build/cscwd-fjsp-agv-freeze.tex")

def esc(s: str) -> str:
    # Protect already-escaped or math later; basic text escape
    reps = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    for a, b in reps:
        s = s.replace(a, b)
    return s

def md_inline(s: str) -> str:
    """Convert inline markdown with math to LaTeX; escape text outside math."""
    # Split on $...$ and \(...\)
    parts = []
    i = 0
    # normalize \( \) to $ $
    s = s.replace("\\(", "$").replace("\\)", "$")
    # also \(C_{\max}\) style already uses backslash-paren in source as \( ... \)
    pattern = re.compile(r"\$[^$]+\$|\\\([^)]+\\\)")
    # First convert \(...\) already done conceptually; source uses \( and \)
    # Re-read: source has \(C_{\max}\) — in the file it's literally backslash-paren
    s2 = ""
    j = 0
    while j < len(s):
        if s.startswith("\\(", j):
            k = s.find("\\)", j)
            if k < 0:
                s2 += s[j]
                j += 1
                continue
            s2 += "$" + s[j+2:k] + "$"
            j = k + 2
        else:
            s2 += s[j]
            j += 1
    s = s2
    out = []
    pos = 0
    for m in re.finditer(r"\$[^$]+\$", s):
        out.append(md_text(s[pos:m.start()]))
        math = m.group(0)
        # unescape accidental escapes inside math from esc - math is raw
        out.append(math)
        pos = m.end()
    out.append(md_text(s[pos:]))
    return "".join(out)

def md_text(s: str) -> str:
    # bold ** **
    pieces = []
    pos = 0
    for m in re.finditer(r"\*\*([^*]+)\*\*", s):
        pieces.append(esc(s[pos:m.start()]) + r"\textbf{" + esc(m.group(1)) + "}")
        pos = m.end()
    rest = esc(s[pos:])
    # italic * *
    rest2 = []
    pos = 0
    tmp = rest
    # links [text](url)
    def link_sub(mm):
        return r"\href{" + mm.group(2).replace("%", r"\%") + "}{" + mm.group(1) + "}"
    # work on original unescaped for links in remaining - simpler pass on original chunk
    # Actually do links before esc on original text path
    return bold_italic_links(s)

def bold_italic_links(s: str) -> str:
    # process links, bold, italic, then escape non-command text carefully
    # Strategy: tokenize
    tokens = []
    i = 0
    while i < len(s):
        if s.startswith("[", i):
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", s[i:])
            if m:
                tokens.append(("link", m.group(1), m.group(2)))
                i += m.end()
                continue
        if s.startswith("**", i):
            j = s.find("**", i+2)
            if j >= 0:
                tokens.append(("bold", s[i+2:j]))
                i = j+2
                continue
        if s.startswith("*", i) and not s.startswith("**", i):
            j = s.find("*", i+1)
            if j >= 0:
                tokens.append(("ital", s[i+1:j]))
                i = j+1
                continue
        if s.startswith("`", i):
            j = s.find("`", i+1)
            if j >= 0:
                tokens.append(("code", s[i+1:j]))
                i = j+1
                continue
        # plain char run until special
        nxt = len(s)
        for mark in ("[", "**", "*", "`"):
            p = s.find(mark, i+1)
            if p != -1:
                nxt = min(nxt, p)
        tokens.append(("text", s[i:nxt]))
        i = nxt
    out = []
    for t in tokens:
        if t[0] == "text":
            out.append(esc(t[1]))
        elif t[0] == "bold":
            out.append(r"\textbf{" + esc(t[1]) + "}")
        elif t[0] == "ital":
            out.append(r"\textit{" + esc(t[1]) + "}")
        elif t[0] == "code":
            out.append(r"\texttt{" + esc(t[1]) + "}")
        elif t[0] == "link":
            url = t[2].replace("\\", "/").replace("%", r"\%").replace("#", r"\#").replace("&", r"\&")
            out.append(r"\url{" + url + "}" if t[1] == t[2] or t[1].startswith("http") else
                       r"\href{" + url + "}{" + esc(t[1]) + "}")
    return "".join(out)

def convert_inline(s: str) -> str:
    # \( math \) -> $ math $
    s2 = ""
    j = 0
    while j < len(s):
        if s.startswith("\\(", j):
            k = s.find("\\)", j)
            if k < 0:
                s2 += s[j]; j += 1; continue
            s2 += "<<" + s[j+2:k] + ">>"  # placeholder
            j = k + 2
        else:
            s2 += s[j]; j += 1
    # Also $ already
    # Split by placeholders and $
    chunks = re.split(r"(<<.*?>>|\$[^$]+\$)", s2)
    out = []
    for c in chunks:
        if not c:
            continue
        if c.startswith("<<") and c.endswith(">>"):
            out.append("$" + c[2:-2] + "$")
        elif c.startswith("$"):
            out.append(c)
        else:
            out.append(bold_italic_links(c))
    return "".join(out)

def parse_table(lines: list[str]) -> str:
    # markdown table
    rows = []
    for ln in lines:
        ln = ln.strip()
        if not ln.startswith("|"):
            continue
        if re.match(r"^\|[\s\-:|]+\|$", ln):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        rows.append(cells)
    if not rows:
        return ""
    ncols = max(len(r) for r in rows)
    # detect numeric align from separator - default center for mid, left first
    colspec = "l" + "c" * (ncols - 1) if ncols > 1 else "l"
    # for our tables: first col l, rest r or c
    if ncols >= 4:
        colspec = "l" + "r" * (ncols - 1)
    body = []
    for i, r in enumerate(rows):
        while len(r) < ncols:
            r.append("")
        cells = [convert_inline(c) for c in r]
        row = " & ".join(cells) + r" \\"
        if i == 0:
            body.append(row)
            body.append(r"\hline")
        else:
            body.append(row)
    return (
        "\\begin{center}\\small\n"
        "\\begin{tabular}{" + colspec + "}\n"
        "\\hline\n"
        + "\n".join(body) + "\n"
        "\\hline\n"
        "\\end{tabular}\n"
        "\\end{center}\n"
    )

def main():
    text = SRC.read_text(encoding="utf-8")
    lines = text.splitlines()

    # Extract title, abstract, keywords
    title = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("# ")), lines[0].strip())
    abstract = ""
    keywords = ""
    body_start = 0
    for i, ln in enumerate(lines):
        if ln.startswith("**Abstract**—") or ln.startswith("**Abstract**"):
            abstract = ln.split("—", 1)[-1].strip() if "—" in ln else ln.replace("**Abstract**", "").strip(" —-")
            # may continue? single line in file
            abstract = re.sub(r"^\*+", "", abstract).rstrip("*")
            # strip bold markers around Abstract already handled
            if abstract.startswith("**—"):
                abstract = abstract[3:]
            abstract = ln
            m = re.match(r"\*\*Abstract\*\*—(.*)", ln)
            if m:
                abstract = m.group(1).strip()
        if ln.startswith("**Keywords**—") or ln.startswith("**Keywords**"):
            m = re.match(r"\*\*Keywords\*\*—(.*)", ln)
            keywords = m.group(1).strip() if m else ""
        if ln.startswith("## I. Introduction"):
            body_start = i
            break

    # Process body from Introduction through References
    sections = []
    i = body_start
    current_sec = None
    current_sub = None
    para_buf = []
    table_buf = []
    in_table = False
    bullet_buf = []

    def flush_para():
        nonlocal para_buf
        if para_buf:
            p = " ".join(para_buf)
            sections.append(("para", convert_inline(p)))
            para_buf = []

    def flush_bullets():
        nonlocal bullet_buf
        if bullet_buf:
            items = [convert_inline(b) for b in bullet_buf]
            sections.append(("itemize", items))
            bullet_buf = []

    def flush_table():
        nonlocal table_buf, in_table
        if table_buf:
            sections.append(("table", parse_table(table_buf)))
            table_buf = []
        in_table = False

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("## "):
            flush_para(); flush_bullets(); flush_table()
            heading = ln[3:].strip()
            # strip "I. " etc
            sections.append(("section", convert_inline(heading)))
            i += 1
            continue
        if ln.startswith("### "):
            flush_para(); flush_bullets(); flush_table()
            heading = ln[4:].strip()
            # A. Shop-floor...
            sections.append(("subsection", convert_inline(heading)))
            i += 1
            continue
        if ln.strip().startswith("|") and "|" in ln.strip()[1:]:
            flush_para(); flush_bullets()
            in_table = True
            table_buf.append(ln)
            i += 1
            continue
        if in_table:
            if ln.strip().startswith("|"):
                table_buf.append(ln)
                i += 1
                continue
            else:
                flush_table()
        if ln.strip().startswith("- "):
            flush_para()
            bullet_buf.append(ln.strip()[2:])
            i += 1
            continue
        else:
            if bullet_buf and ln.strip() == "":
                flush_bullets()
                i += 1
                continue
            if bullet_buf and not ln.strip().startswith("- "):
                flush_bullets()
        if ln.strip() == "" or ln.strip() == "---":
            flush_para()
            i += 1
            continue
        if ln.startswith("#"):
            i += 1
            continue
        # table caption lines like **TABLE I.**
        if ln.startswith("**TABLE"):
            flush_para(); flush_bullets(); flush_table()
            cap = ln.strip("*").strip()
            # **TABLE I.** text
            cap = re.sub(r"^\*\*|\*\*$", "", ln).strip()
            cap = ln.replace("**", "")
            sections.append(("caption", convert_inline(cap)))
            i += 1
            continue
        para_buf.append(ln.strip())
        i += 1
    flush_para(); flush_bullets(); flush_table()

    # Build LaTeX
    kw = ", ".join([k.strip() for k in keywords.split(",")]) if keywords else "flexible job shop, AGV, LNS"
    preamble = r"""\documentclass[conference]{IEEEtran}
\IEEEoverridecommandlockouts
\usepackage{cite}
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{algorithmic}
\usepackage{graphicx}
\usepackage{textcomp}
\usepackage{xcolor}
\usepackage{booktabs}
\usepackage{url}
\usepackage{hyperref}
\usepackage{multirow}
\hyphenation{op-tical net-works semi-conduc-tor}
\begin{document}

\title{""" + esc(title) + r"""}

\author{\IEEEauthorblockN{Ding Junwen}
\IEEEauthorblockA{\textit{Independent Researcher}\\
Email: [redacted for measure]}}

\maketitle

\begin{abstract}
""" + convert_inline(abstract) + r"""
\end{abstract}

\begin{IEEEkeywords}
""" + esc(kw) + r"""
\end{IEEEkeywords}

"""

    body = []
    pending_caption = None
    for kind, payload in sections:
        if kind == "section":
            # Use \section{Introduction} without roman numeral if present
            h = payload
            h = re.sub(r"^[IVX]+\.\s*", "", h)
            if h.lower().startswith("references"):
                # IEEEtran already titles thebibliography "References"
                body.append(r"\enlargethispage{4\baselineskip}")
                body.append(r"\begin{thebibliography}{00}")
            else:
                body.append(r"\section{" + h + "}")
        elif kind == "subsection":
            h = payload
            h = re.sub(r"^[A-Z]\.\s*", "", h)
            body.append(r"\subsection{" + h + "}")
        elif kind == "para":
            # References entries [1] ...
            if payload.startswith("[") and re.match(r"^\[\d+\]", payload):
                # bibitem
                m = re.match(r"^\[(\d+)\]\s*(.*)", payload)
                if m:
                    body.append(r"\bibitem{b" + m.group(1) + "} " + m.group(2))
                else:
                    body.append(payload + "\n")
            else:
                body.append(payload + "\n")
        elif kind == "itemize":
            body.append(r"\begin{itemize}")
            for it in payload:
                body.append(r"\item " + it)
            body.append(r"\end{itemize}")
        elif kind == "caption":
            pending_caption = payload
        elif kind == "table":
            cap = pending_caption or "Results."
            pending_caption = None
            # Extract TABLE I. vs rest
            m = re.match(r"TABLE\s+([IVX]+)\.\s*(.*)", cap, re.I)
            if m:
                label = m.group(1)
                captxt = m.group(2)
            else:
                label = "X"
                captxt = cap
            body.append(r"\begin{table}[!t]")
            body.append(r"\caption{" + captxt + "}")
            body.append(r"\label{tab:" + label + "}")
            body.append(r"\centering")
            # payload already has center/tabular - strip outer center
            tab = payload.replace(r"\begin{center}\small", "").replace(r"\end{center}", "")
            body.append(r"{\footnotesize")
            body.append(tab)
            body.append(r"}")
            body.append(r"\end{table}")

    # Close thebibliography if opened
    tex_body = "\n".join(body)
    if r"\begin{thebibliography}" in tex_body and r"\end{thebibliography}" not in tex_body:
        tex_body += "\n\\end{thebibliography}\n"

    tex_body += "\n\\end{document}\n"
    OUT.write_text(preamble + tex_body, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
