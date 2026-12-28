#!/usr/bin/env python3
"""课题组中英文论文初稿「确定性形式」静态自检脚本（纯 Python 标准库，零外部依赖）。

设计边界（薄脚本 + 厚语义审稿）：
- 本脚本只负责 **A 类确定性形式规则**（不依赖上下文语义即可判对错的标点、空格、引用排版、
  拼写、硬语法、专有名词大小写一致性、全拼/缩写重复、术语一致性与摘要格式硬约束），
  所有同类命中自动聚合（默认同类 >3 处折叠，可用 --verbose 展开），确保高信噪比、防刷屏。
- 凡依赖上下文语义的问题（如 `=` 是定义还是赋值、程度词是否有量化支撑、段落逻辑与翻译腔、
  是否文献流水账、公式叙事连贯性、Remark 是否有实质新信息），一律交由 Agent 结合 references/ 语义审稿。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

# 英文 A 类确定性规则：(rule_id, regex, category, severity, message)
EN_DETERMINISTIC_RULES = [
    ("en_hype_hard", r"\b(?:very\s+excellent|completely\s+novel|very\s+novel|huge\s+difficult(?:y|ies))\b", "确定性用词错误", "WARN", "禁用绝对/重复夸张修饰（如 very excellent / completely novel / huge difficulty）"),
    ("en_first_person_I", r"\bI\s+(?:propose|derive|present|show|prove|consider|develop|analyze|study|obtain|compare)\b", "人称硬规范", "WARN", "禁用第一人称单数 'I'：请改用 'We' 或客观语态"),
    ("en_redundant_conj", r"\bBecause\b[^.\n]{0,180}\btherefore\b|\bAlthough\b[^.\n]{0,180}\bbut\b", "语法硬错", "WARN", "英文连词不可成对冗余（Because...therefore / Although...but）"),
    ("en_chinglish_hard", r"\b(?:well\s+proposed|we\s+devote\s+to|to\s+be\s+called\s+as|difficultly\s+solved)\b", "确定性搭配错误", "INFO", "不地道固定搭配（建议改用 proposed / focus on / referred to as / difficult to solve）"),
    ("en_typo_liner", r"\bliner\s+matrix\s+inequalit", "拼写错误", "WARN", "疑似拼写错误 'liner'：应为 'linear matrix inequalit...'"),
    ("en_considerable_plural", r"\bconsiderable\s+(?:interests|methods|approaches|papers|works|results|studies|difficulties|challenges|problems|systems|schemes|algorithms)\b", "语法硬错", "WARN", "'considerable' 仅修饰不可数名词（如 considerable interest/attention），不可修饰可数复数名词"),
    ("en_a_set_of_plural", r"\ba\s+set\s+of\s+[a-z0-9-]+\s+(?:are|were|have)\b", "主谓一致", "INFO", "'a set of + 复数名词' 作主语时谓语通常用单数（is/was/has）"),
]

# 中文 A 类确定性规则
ZH_DETERMINISTIC_RULES = [
    ("zh_colloquial_hard", r"非常优秀|极其完美|十分出色|一下子就能", "口语/夸张硬错", "WARN", "禁用情绪化或口语表达，请改为客观严谨的学术表述"),
    ("zh_first_person_I", r"(?:我认为|我觉得|我提出|我设计|笔者认为|笔者觉得|我们觉得)", "人称硬规范", "WARN", "禁用第一人称单数或口语主语，请统一使用「本文」「本章」或客观表述"),
]

# 中英文通用 LaTeX A 类纯形式排版规则
LATEX_DETERMINISTIC_RULES = [
    ("latex_diag_upright", r"(?<!\\mathrm\{)(?<!\\hbox\{)(?<!\\text\{)(?<!\\operatorname\{)\\diag\b|(?<!\\)(?<![A-Za-z])diag\s*\{", "LaTeX排版", "INFO", "对角矩阵 diag 应设为正体：建议 \\mathrm{diag}\\{...\\} 或 \\hbox{diag}\\{...\\}"),
    ("latex_range_dash", r"(?:Figs?\.~?\d+\s*-\s*\d+|\(\d+\)\s*-\s*\(\d+\)|\b(?:eqs?|equations?)\.?~?\(\d+\)\s*-\s*\(\d+\))", "LaTeX排版", "INFO", "编号范围疑似误用单横线 '-'：LaTeX 范围连接应使用双横线 '--'"),
    ("latex_comma_cdots", r",\s*\\cdots\s*,", "LaTeX排版", "INFO", "逗号分隔序列应使用偏下省略号 \\ldots 而非居中省略号 \\cdots"),
    ("latex_double_eqref_paren", r"[\(（]\s*\\eqref\{[^}]+\}\s*[\)）]", "引用格式", "WARN", "\\eqref{} 自带括号，外层不要再套括号（改为直接写 \\eqref{...}）"),
    ("latex_cite_typo", r"\\(?:city|citetyp|citte|erqef|eqrfe)\s*\{", "引用格式", "WARN", "疑似 LaTeX 引用命令拼写错误（如 \\city / \\citte / \\eqrfe）"),
]

# 已知固定大小写专有名词（忽略大小写匹配后核查是否统一/误小写）
PROPER_NOUN_CANON = {
    "markov": "Markov",
    "markovian": "Markovian",
    "lyapunov": "Lyapunov",
    "gaussian": "Gaussian",
    "bernoulli": "Bernoulli",
    "lagrange": "Lagrange",
    "lagrangian": "Lagrangian",
    "kalman": "Kalman",
    "schur": "Schur",
    "euclidean": "Euclidean",
    "laplacian": "Laplacian",
    "zeno": "Zeno",
    "flexray": "FlexRay",
    "simulink": "Simulink",
    "gazebo": "Gazebo",
    "matlab": "MATLAB",
    "bayes": "Bayes",
    "bayesian": "Bayesian",
    "hilbert": "Hilbert",
    "jensen": "Jensen",
    "young": None,  # 普通形容词冲突，跳过
}

# 常见英文标题/缩写/平台与占位符不参与缩写误报
IGNORED_ABBRS = {
    "AI", "ID", "OK", "VS", "II", "III", "IV", "VI", "VII", "VIII", "IX",
    "OR", "AND", "IN", "ON", "OF", "TO", "FOR", "AT", "BY", "AS", "IS", "IT", "NO", "SO",
    "MATH", "CMD", "FILE", "IDENT",
    "MATLAB", "ROS", "ROS2", "CPU", "GPU", "PDF", "CSV", "JSON", "YAML", "URL", "API", "RGB", "IEEE", "IFAC", "GB",
}

# 中文缩写定义正则：支持「中文全称（English Full Name, ABBR）」「中文全称（ABBR）」「中文全称（ABBR，简短附注）」
# 要求缩写至少含 2 个大写字母，避免误匹配 Gazebo/Ubuntu 等普通首字母大写英文词
ZH_ABBR_DEF_RX = re.compile(
    r"([\u4e00-\u9fff]{2,12})[（(]"
    r"(?:(?:[A-Za-z0-9\-\s'/]+[,，]\s*)|(?:简称|缩写为?)\s*)?"
    r"((?=(?:[a-z0-9\-]*[A-Z]){2})[A-Z][A-Za-z0-9\-]{1,7}s?)"
    r"(?:\s*[,，、；;][^）)]{0,40})?[）)]"
)

EN_ABBR_DEF_RX = re.compile(
    r"\b([A-Za-z][A-Za-z\-]+(?:\s+[A-Za-z][A-Za-z\-]+){1,4})\s*\(([A-Z][A-Za-z0-9\-]{1,7}s?)\)"
)

EN_ABBR_EXCEPTIONS = {"e.g.", "i.e.", "etc.", "et al.", "Fig.", "Figs.", "Eq.", "Eqs.", "Sec.", "Vol.", "No.", "pp.", "Ref.", "Refs.", "Thm.", "Def.", "vs.", "St.", "Dr.", "Prof.", "Mr.", "Ms.", "Ph.D.", "U.S."}


def detect_language(text: str) -> str:
    plain = re.sub(r"\\[A-Za-z]+", " ", text)
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", plain))
    en_words = len(re.findall(r"[A-Za-z]{2,}", plain))
    return "zh" if zh_chars >= 6 and zh_chars * 2 >= en_words else "en"


def strip_comment(line: str) -> str:
    """去除未被转义的 LaTeX 行尾注释 %..."""
    out = []
    i = 0
    while i < len(line):
        if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
            break
        out.append(line[i])
        i += 1
    return "".join(out)


def strip_inline_math_and_cmds(line: str) -> str:
    """剥离行内公式、文件名与常见 LaTeX 命令参数，减少标点与大小写检测误报。"""
    s = re.sub(r"\$[^$]*\$", " MATH ", line)
    s = re.sub(r"\\allowbreak\{\}", "", s)
    s = re.sub(r"\\verb([^A-Za-z]).*?\1", " CMD ", s)
    s = re.sub(
        r"\\(?:cite|citep|citet|ref|eqref|label|includegraphics|bicaption|caption|definecolor|newcommand|bibliographystyle|bibliography|documentclass|url|href|path|texttt|fignote|tabnote)\*?(?:\[[^\]]*\])?\{[^}]*\}",
        " CMD ",
        s,
    )
    # 剥离常见代码/文件名（如 gains_gazebo_detm.json、config.yaml）
    s = re.sub(r"\b[A-Za-z0-9_\\\-]+\.(?:json|yaml|yml|py|tex|png|jpg|pdf|eps|csv|txt|md)\b", " FILE ", s)
    s = re.sub(r"[A-Za-z0-9]+\\_[A-Za-z0-9_\\]+", " IDENT ", s)
    return s


def strip_math_envs_mask(lines: list[str]) -> list[bool]:
    """标记每一行是否位于行间公式/参考文献/代码块/表格环境中，避免误扫内部符号。"""
    in_skip = False
    skip_envs = {"equation", "equation*", "align", "align*", "gather", "gather*", "eqnarray", "eqnarray*", "thebibliography", "verbatim", "lstlisting", "minted"}
    mask = []
    for line in lines:
        s = strip_comment(line)
        begins = re.findall(r"\\begin\{([^}]+)\}", s)
        ends = re.findall(r"\\end\{([^}]+)\}", s)
        was_skip = in_skip
        if any(b in skip_envs for b in begins):
            in_skip = True
        mask.append(was_skip or in_skip)
        if any(e in skip_envs for e in ends):
            in_skip = False
    return mask


def is_heading_or_caption(line: str) -> bool:
    return bool(re.match(r"^\s*\\(?:chapter|section|subsection|subsubsection|paragraph|caption|bicaption|fignote|tabnote|title|ckeywords|keywords|ekeywords)\*?(?:\[|\{)", line))


def add_regex_hits(lines: list[str], rules: list[tuple], raw_hits: list[dict], skip_mask: list[bool] | None = None, flags: int = 0) -> None:
    for rule_id, pat, category, severity, msg in rules:
        rx = re.compile(pat, flags)
        for idx, line in enumerate(lines, 1):
            if skip_mask and skip_mask[idx - 1]:
                continue
            code = strip_comment(line)
            if not code.strip():
                continue
            for m in rx.finditer(code):
                raw_hits.append({
                    "rule_id": rule_id,
                    "line": idx,
                    "category": category,
                    "severity": severity,
                    "match": m.group(0)[:60],
                    "message": msg,
                })


def scan_latex_structure(lines: list[str], raw_hits: list[dict]) -> None:
    """检查确定性的 LaTeX 源码结构排版问题（空行拆句、公式前空行、行内 $ 数量异常）。"""
    prev_blank = False
    prev_nonempty = ""
    skip_mask = strip_math_envs_mask(lines)

    for idx, line in enumerate(lines, 1):
        # 纯注释行（以 % 开头）在 TeX 中不会产生换段 \par，直接跳过并保留此前的空行状态
        if line.lstrip().startswith("%"):
            continue
        code = strip_comment(line)
        stripped = code.strip()
        if not stripped:
            prev_blank = True
            continue

        is_display_eq = bool(re.match(r"^(?:\\begin\{(?:equation|align|gather|eqnarray)\*?\}|\$\$)", stripped))
        is_inline_math_start = bool(re.match(r"^\$[^$]+\$", stripped))

        if prev_blank and is_inline_math_start and prev_nonempty.endswith(("，", ",", "、", "：", ":")):
            raw_hits.append({
                "rule_id": "latex_blank_breaks_sentence",
                "line": idx,
                "category": "LaTeX排版",
                "severity": "WARN",
                "match": stripped[:40],
                "message": "逗号/冒号后存在多余空行再接行内公式，LaTeX 会将半句话硬拆为两个自然段并产生首行缩进",
            })
        elif prev_blank and is_display_eq and prev_nonempty and not re.match(r"^\\(?:chapter|section|subsection|subsubsection|begin\{)", prev_nonempty):
            raw_hits.append({
                "rule_id": "latex_blank_before_display_eq",
                "line": idx,
                "category": "LaTeX排版",
                "severity": "INFO",
                "match": stripped[:40],
                "message": "行间公式前存在空行：LaTeX 会按换段处理，可能增大段距或导致分页时公式被孤立至页首（建议删空行或用 % 分隔）",
            })

        # 单行未转义 $ 个数为奇数（非 $$）提示可能漏闭合
        if not skip_mask[idx - 1] and "$$" not in stripped:
            single_dollars = len(re.findall(r"(?<!\\)\$", stripped))
            if single_dollars % 2 == 1:
                raw_hits.append({
                    "rule_id": "latex_unmatched_dollar",
                    "line": idx,
                    "category": "公式格式",
                    "severity": "WARN",
                    "match": stripped[:40],
                    "message": "该行行内公式 '$' 数量为奇数，请核对是否存在未闭合或跨行断开的公式",
                })

        prev_blank = False
        prev_nonempty = stripped


def scan_ref_and_cite_spacing(lines: list[str], skip_mask: list[bool], raw_hits: list[dict], lang: str) -> None:
    """检查 \\ref / \\eqref / \\cite 引用前后的空格与风格一致性。"""
    # 英文：Fig./Table/Section/Theorem/Lemma/Remark/Corollary 后接 \ref 应使用不可断行空格 ~
    en_ref_labels = r"\b(?:Figs?|Tables?|Sections?|Secs?|Theorems?|Lemmas?|Remarks?|Corollary|Corollaries|Definitions?|Assumptions?|Algorithms?|Eqs?|Equations?)\.?"
    for idx, line in enumerate(lines, 1):
        if skip_mask[idx - 1]:
            continue
        code = strip_comment(line)
        if not code.strip():
            continue

        # 英文单词紧贴 \cite{ 没有空格或 ~
        for m in re.finditer(r"[A-Za-z0-9\)]\\cite[pt]?\{", code):
            raw_hits.append({
                "rule_id": "cite_missing_space",
                "line": idx,
                "category": "引用空格",
                "severity": "INFO",
                "match": m.group(0),
                "message": "英文词/数字与 \\cite{} 之间缺少空格或不可断行空格 '~'",
            })

        # 英文引用词后用了普通空格或无空格（而非 ~）接 \ref
        if lang == "en":
            for m in re.finditer(en_ref_labels + r"(?: +|)\\ref\{", code):
                raw_hits.append({
                    "rule_id": "en_ref_use_tilde",
                    "line": idx,
                    "category": "引用空格",
                    "severity": "INFO",
                    "match": m.group(0),
                    "message": "英文引用标签与 \\ref{} 之间建议使用不可断行空格 '~'（如 Fig.~\\ref{...}），避免行尾断行",
                })

        # \cite{...} 内多条文献逗号后建议一致空格（只抓明确缺空格但先不做硬要求，仅抓 \ref 与前词无空格且非中文）
        # 标点后紧接 \cite{} 在英文中常见但不规范（如 "methods. \cite{1}"）
        for m in re.finditer(r"[,.;:]\s*\\cite[pt]?\{", code):
            if lang == "en":
                raw_hits.append({
                    "rule_id": "en_cite_after_punct",
                    "line": idx,
                    "category": "引用位置",
                    "severity": "INFO",
                    "match": m.group(0),
                    "message": "英文文献引用 \\cite{} 通常置于句末标点之前（如 methods \\cite{1}.）",
                })

    # 全文级混用检查（如 中文「图\ref」「图 \ref」「图~\ref」和「式\eqref」「式 \eqref」「式~\eqref」）
    for noun, cmd in [("图", r"\\ref\{"), ("表", r"\\ref\{"), ("式", r"\\eqref\{")]:
        c_none = c_sp = c_tilde = 0
        for idx, line in enumerate(lines, 1):
            if skip_mask[idx - 1]:
                continue
            code = strip_comment(line)
            c_none += len(re.findall(noun + cmd, code))
            c_sp += len(re.findall(noun + r" +" + cmd, code))
            c_tilde += len(re.findall(noun + r"~" + cmd, code))
        used = [(k, v) for k, v in [("无空格", c_none), ("普通空格", c_sp), ("~", c_tilde)] if v > 0]
        if len(used) >= 2:
            desc = " / ".join(f"{k}({v})" for k, v in used)
            raw_hits.append({
                "rule_id": f"zh_ref_spacing_mix_{noun}",
                "line": 0,
                "category": "引用格式统一",
                "severity": "INFO",
                "match": f"{noun}引用: {desc}",
                "message": f"全文「{noun}」与交叉引用命令之间的间距不统一（{desc}），建议统一为一种（推荐 '~' 或无空格）",
            })


def scan_case_consistency(lines: list[str], skip_mask: list[bool], raw_hits: list[dict], lang: str) -> None:
    """检查专有名词大小写误写、同词大小写混用及节标题大小写风格一致性。"""
    # 1. 已知专有名词误小写（排除 LaTeX 命令与 \label/\ref/\cite 参数）
    for idx, line in enumerate(lines, 1):
        if skip_mask[idx - 1]:
            continue
        code = strip_comment(line)
        cleaned = strip_inline_math_and_cmds(code)
        for m in re.finditer(r"\b([A-Za-z]+)\b", cleaned):
            word = m.group(1)
            lw = word.lower()
            if lw in PROPER_NOUN_CANON and PROPER_NOUN_CANON[lw] is not None:
                canon = PROPER_NOUN_CANON[lw]
                if word != canon:
                    raw_hits.append({
                        "rule_id": f"case_proper_{lw}",
                        "line": idx,
                        "category": "大小写规范",
                        "severity": "WARN",
                        "match": f"{word} (应为 {canon})",
                        "message": f"专有名词大小写不规范：'{word}' 应写作 '{canon}'",
                    })

    # 2. 英文多词固定术语或非句首大写词与小写混用（跳过标题/公式/参考文献）
    if lang == "en":
        term_forms: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
        for idx, line in enumerate(lines, 1):
            if skip_mask[idx - 1] or is_heading_or_caption(line):
                continue
            code = strip_comment(line)
            cleaned = strip_inline_math_and_cmds(code)
            # 检测大写缩写 vs 全小写/首字母大写混用（仅针对 >=3 字母全大写且已在文中出现的术语）
            for m in re.finditer(r"\b([A-Z]{3,8})\b", cleaned):
                ab = m.group(1)
                if ab in IGNORED_ABBRS or ab.lower() == "cmd" or ab == "MATH":
                    continue
                term_forms[ab.lower()][ab].append(idx)
        for lw, forms in list(term_forms.items()):
            # 检查正文里是否有同拼写的小写或混合形态（仅当存在全大写形式时）
            pat = re.compile(rf"\b{re.escape(lw)}\b", re.IGNORECASE)
            for idx, line in enumerate(lines, 1):
                if skip_mask[idx - 1] or is_heading_or_caption(line):
                    continue
                cleaned = strip_inline_math_and_cmds(strip_comment(line))
                for m in pat.finditer(cleaned):
                    w = m.group(0)
                    if w != lw.upper():
                        term_forms[lw][w].append(idx)
            if len(forms) >= 2:
                # 排除正常的复数或完全无关单词，仅保留确有大小写差异的组合
                summary = ", ".join(f"{k}({len(v)})" for k, v in sorted(forms.items()))
                first_ln = min(v[0] for v in forms.values())
                raw_hits.append({
                    "rule_id": f"case_abbr_mix_{lw}",
                    "line": first_ln,
                    "category": "大小写统一",
                    "severity": "INFO",
                    "match": summary,
                    "message": f"同一术语/缩写大小写形式混用：{summary}，请核对全文统一",
                })

        # 3. 英文小节标题（\section / \subsection）大小写风格一致性（Title Case vs Sentence case）
        sec_title_case: list[int] = []
        sec_sentence_case: list[int] = []
        minor = {"a", "an", "the", "of", "in", "on", "at", "for", "with", "via", "to", "and", "or", "by", "from", "under", "over", "as"}
        for idx, line in enumerate(lines, 1):
            m = re.match(r"^\s*\\(?:section|subsection)\*?\{([^}]+)\}", strip_comment(line))
            if not m:
                continue
            words = [w for w in re.findall(r"[A-Za-z]+", m.group(1)) if w.lower() not in minor]
            if len(words) < 3:
                continue
            content_rest = words[1:]
            upper_ratio = sum(1 for w in content_rest if w[0].isupper()) / len(content_rest)
            if upper_ratio >= 0.8:
                sec_title_case.append(idx)
            elif upper_ratio == 0.0:
                sec_sentence_case.append(idx)
        if sec_title_case and sec_sentence_case:
            raw_hits.append({
                "rule_id": "en_heading_case_mix",
                "line": min(sec_title_case + sec_sentence_case),
                "category": "标题大小写一致",
                "severity": "INFO",
                "match": f"TitleCase({len(sec_title_case)}) vs SentenceCase({len(sec_sentence_case)})",
                "message": "小节标题混用了 Title Case（实词首字母大写）与 Sentence case（仅首词大写），请全文统一",
            })


def extract_body_for_abbr_count(text: str) -> str:
    """提取正文中读者可见内容用于统计缩写出现次数（剔除注释、摘要及 label/ref/cite/路径命令）。"""
    no_comments = "\n".join(strip_comment(ln) for ln in text.splitlines())
    no_abs = re.sub(
        r"\\begin\{(?:abstract|cabstract|eabstract)\}.*?\\end\{(?:abstract|cabstract|eabstract)\}",
        " ",
        no_comments,
        flags=re.DOTALL | re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\\(?:cite|citep|citet|ref|eqref|label|includegraphics|url|href|path|input|include|subfile)\*?(?:\[[^\]]*\])?\{[^}]*\}",
        " ",
        no_abs,
    )
    return cleaned


def count_abbr_occurrences(body_text: str, abbr: str) -> int:
    """按非 ASCII 字母数字边界统计缩写在正文中的出现次数（兼容中英紧贴及末尾单复数 s）。"""
    if abbr.endswith("s") and len(abbr) >= 3:
        pat = rf"(?<![A-Za-z0-9_]){re.escape(abbr[:-1])}s?(?![A-Za-z0-9_])"
    else:
        pat = rf"(?<![A-Za-z0-9_]){re.escape(abbr)}s?(?![A-Za-z0-9_])"
    return len(re.findall(pat, body_text))


def extract_en_abbr_phrase(raw_phrase: str, abbr: str) -> str | None:
    """从 (ABBR) 前捕获的词串中精确截取与缩写首字母对齐的英文全拼，避免吞入前缀动词/冠词。"""
    if abbr in IGNORED_ABBRS:
        return None
    a_clean = re.sub(r"[^A-Z]", "", abbr[:-1] if abbr.endswith("s") and len(abbr) >= 3 else abbr)
    if len(a_clean) < 2:
        return None
    # 按空格切分为词元，保留连字符复合词（如 multi-agent、event-triggered）
    tokens = raw_phrase.split()
    if len(tokens) < 1:
        return None
    # 从右向左寻找最短且首字母与缩写匹配良好的后缀
    for start in range(len(tokens) - 1, -1, -1):
        cand_tokens = tokens[start:]
        sub_words = [w for t in cand_tokens for w in t.split("-") if w]
        if len(sub_words) < len(a_clean):
            continue
        inits = "".join(w[0].upper() for w in sub_words)
        if inits[0] != a_clean[0] or inits[-1] != a_clean[-1]:
            continue
        # 检查 a_clean 各字母是否按序出现在 inits 中
        pos = 0
        matched = 0
        for ch in a_clean:
            idx = inits.find(ch, pos)
            if idx != -1:
                matched += 1
                pos = idx + 1
        if matched == len(a_clean) and len(sub_words) <= len(a_clean) + 2:
            return " ".join(cand_tokens)
    return None


def scan_full_form_after_abbr(
    text: str,
    lines: list[str],
    skip_mask: list[bool],
    raw_hits: list[dict],
    lang: str,
    check_unused_abbr: bool = True,
) -> None:
    """检测正文缩写重复定义、定义后从未使用（仅出现 1 次），以及英文定义后复用全拼。"""
    # 剔除摘要范围，避免把“摘要独立模块”里的正常定义误算进正文
    abs_ranges: list[tuple[int, int]] = []
    for m in re.finditer(r"\\begin\{(?:abstract|cabstract|eabstract)\}.*?\\end\{(?:abstract|cabstract|eabstract)\}", text, re.DOTALL | re.IGNORECASE):
        s_ln = text[:m.start()].count("\n") + 1
        e_ln = text[:m.end()].count("\n") + 1
        abs_ranges.append((s_ln, e_ln))

    def in_abstract(ln: int) -> bool:
        return any(s <= ln <= e for s, e in abs_ranges)

    body_for_count = extract_body_for_abbr_count(text) if check_unused_abbr else ""

    if lang == "en":
        # 匹配英文定义："full multi word phrase (ABBR)"，限定 2~5 个词，避免把一整句话吞进来
        defs: dict[str, tuple[str, list[int]]] = {}
        for idx, line in enumerate(lines, 1):
            if skip_mask[idx - 1] or in_abstract(idx) or is_heading_or_caption(line):
                continue
            cleaned = strip_inline_math_and_cmds(strip_comment(line))
            for m in EN_ABBR_DEF_RX.finditer(cleaned):
                raw_phrase, abbr = m.group(1).strip(), m.group(2).strip()
                phrase = extract_en_abbr_phrase(raw_phrase, abbr)
                if not phrase:
                    continue
                if abbr in defs:
                    defs[abbr][1].append(idx)
                else:
                    defs[abbr] = (phrase, [idx])

        # 检查正文重复定义、仅定义未使用 & 定义后又重复出现英文全拼
        for abbr, (phrase, def_lines) in defs.items():
            if len(def_lines) > 1:
                raw_hits.append({
                    "rule_id": f"en_abbr_redefined_{abbr}",
                    "line": def_lines[1],
                    "category": "缩写重复定义",
                    "severity": "WARN",
                    "match": f"({abbr}) 定义于 {', '.join(f'L{n}' for n in def_lines[:4])}",
                    "message": f"缩写 ({abbr}) 在正文中被重复定义 {len(def_lines)} 次（摘要除外，正文通常只在首次出现时定义一次）",
                })
            if check_unused_abbr and count_abbr_occurrences(body_for_count, abbr) <= 1:
                raw_hits.append({
                    "rule_id": f"en_abbr_used_once_{abbr}",
                    "line": def_lines[0],
                    "category": "缩写定义未复用",
                    "severity": "INFO",
                    "match": f"{phrase} ({abbr}) 仅出现 1 次",
                    "message": f"正文 L{def_lines[0]} 定义了缩写 ({abbr})，但后续正文未再使用，若不复用建议直接删去括注缩写",
                })
            first_ln = def_lines[0]
            # 容忍连字符/空格差异及末尾单复数 s
            p_pat = r"\b" + r"[\s\-]+".join(re.escape(w) for w in re.split(r"[\s\-]+", phrase) if w) + r"s?\b"
            rx_full = re.compile(p_pat, re.IGNORECASE)
            reused_lines: list[int] = []
            for idx, line in enumerate(lines, 1):
                if idx <= first_ln or skip_mask[idx - 1] or in_abstract(idx) or is_heading_or_caption(line):
                    continue
                cleaned = strip_inline_math_and_cmds(strip_comment(line))
                for m in rx_full.finditer(cleaned):
                    # 若紧跟 (ABBR) 则是重复定义，已由上面报出
                    after = cleaned[m.end():m.end() + 15]
                    if re.match(rf"\s*\({re.escape(abbr)}\)", after):
                        continue
                    reused_lines.append(idx)
            if reused_lines:
                sample = ", ".join(f"L{n}" for n in reused_lines[:5])
                more = f" 等共 {len(reused_lines)} 处" if len(reused_lines) > 5 else f"（共 {len(reused_lines)} 处）"
                raw_hits.append({
                    "rule_id": f"en_full_after_abbr_{abbr}",
                    "line": reused_lines[0],
                    "category": "缩写后复用全拼",
                    "severity": "INFO",
                    "match": f"{phrase} ({abbr}) 定义于 L{first_ln}，后文又见于 {sample}{more}",
                    "message": f"正文 L{first_ln} 已定义缩写 ({abbr})，后文再次写出全拼「{phrase}」，建议统一使用缩写",
                })
    else:
        # 中文标准定义：「中文全称（English Full Name, ABBR）」「中文全称（ABBR）」或带附注「中文全称（ABBR，附注）」
        # 中文语境允许在概述/小结/复合术语中自然保留中文全称，因此不检查 zh_full_after_abbr，仅查重复定义与定义后未使用
        zh_defs: dict[str, tuple[str, list[int]]] = {}
        for idx, line in enumerate(lines, 1):
            if skip_mask[idx - 1] or in_abstract(idx) or is_heading_or_caption(line):
                continue
            cleaned = strip_inline_math_and_cmds(strip_comment(line))
            for m in ZH_ABBR_DEF_RX.finditer(cleaned):
                zh_term, abbr = m.group(1), m.group(2)
                if abbr in IGNORED_ABBRS:
                    continue
                zh_term = re.sub(r"^(?:了|一种|针对|考虑|基于|提出|采用|设计|研究|利用|使用|具有|引入|构建|在|为|对|和|与|及|的|是|而|该)", "", zh_term)
                if len(zh_term) < 2:
                    continue
                if abbr in zh_defs:
                    zh_defs[abbr][1].append(idx)
                else:
                    zh_defs[abbr] = (zh_term, [idx])

        for abbr, (zh_term, def_lines) in zh_defs.items():
            if len(def_lines) > 1:
                raw_hits.append({
                    "rule_id": f"zh_abbr_redefined_{abbr}",
                    "line": def_lines[1],
                    "category": "缩写重复定义",
                    "severity": "WARN",
                    "match": f"{zh_term}({abbr}) 定义于 {', '.join(f'L{n}' for n in def_lines[:4])}",
                    "message": f"中文正文中缩写 ({abbr}) 被重复定义 {len(def_lines)} 次（摘要除外，建议正文仅在首次出现时定义一次）",
                })
            if check_unused_abbr and count_abbr_occurrences(body_for_count, abbr) <= 1:
                raw_hits.append({
                    "rule_id": f"zh_abbr_used_once_{abbr}",
                    "line": def_lines[0],
                    "category": "缩写定义未复用",
                    "severity": "INFO",
                    "match": f"{zh_term}({abbr}) 仅出现 1 次",
                    "message": f"正文 L{def_lines[0]} 定义了缩写 ({abbr})，但后续正文未再使用，若不复用建议直接写中文全称、删去括注缩写",
                })


def scan_english_form(text: str, lines: list[str], skip_mask: list[bool], raw_hits: list[dict]) -> None:
    add_regex_hits(lines, EN_DETERMINISTIC_RULES, raw_hits, skip_mask=skip_mask, flags=re.IGNORECASE)

    for idx, line in enumerate(lines, 1):
        if skip_mask[idx - 1]:
            continue
        code = strip_comment(line)
        if not code.strip():
            continue
        cleaned = strip_inline_math_and_cmds(code)

        # 1. 英文模式误用全角中文标点
        for m in re.finditer(r"[，。；：！？、（）“”‘’]", cleaned):
            raw_hits.append({
                "rule_id": "en_fullwidth_punct",
                "line": idx,
                "category": "中英文标点",
                "severity": "WARN",
                "match": m.group(0),
                "message": "英文正文中误用了中文全角标点，请改为半角英文标点",
            })

        # 2. 英文标点前多出空格（如 "results ," / "system ."）
        for m in re.finditer(r"[A-Za-z0-9\)]\s+([,.;:!?])(?!\d)", cleaned):
            # 排除 LaTeX 占位符后紧接标点的情况
            snippet = cleaned[max(0, m.start() - 6):m.end()]
            if any(tok in snippet for tok in ("MATH", "CMD", "FILE", "IDENT")):
                continue
            raw_hits.append({
                "rule_id": "en_space_before_punct",
                "line": idx,
                "category": "标点空格",
                "severity": "WARN",
                "match": m.group(0).strip(),
                "message": "英文标点前不应有空格（如应写 'word,' 而非 'word ,'）",
            })

        # 3. 英文标点后缺少空格（排除小数、URL、常见缩写如 e.g. / i.e. / Fig. 等）
        for m in re.finditer(r"(?<![A-Za-z0-9\\])([,;:])([A-Za-z])|([A-Za-z]{2,})([,;:])([A-Za-z])", cleaned):
            # 第一分支应对 "s ,however" 这种标点前已有空格、标点后又缺空格的情况
            raw_hits.append({
                "rule_id": "en_missing_space_after_punct",
                "line": idx,
                "category": "标点空格",
                "severity": "WARN",
                "match": m.group(0),
                "message": "英文逗号/分号/冒号后应有一个空格（如应写 'a, b' 而非 'a,b'）",
            })
        for m in re.finditer(r"([A-Za-z]{2,})\.([A-Z][a-z])", cleaned):
            token = m.group(1) + "."
            if token not in EN_ABBR_EXCEPTIONS and m.group(0) not in ("Ph.D", "U.S", "e.g", "i.e"):
                raw_hits.append({
                    "rule_id": "en_missing_space_after_period",
                    "line": idx,
                    "category": "标点空格",
                    "severity": "WARN",
                    "match": m.group(0),
                    "message": "英文句号后缺少空格（若非缩写，请改为 'end. Next'）",
                })

    # 英文摘要纯形式检查与缩写独立性
    m_abs = re.search(r"\\begin\{(?:abstract|eabstract)\}(.*?)\\end\{(?:abstract|eabstract)\}", text, re.DOTALL | re.IGNORECASE)
    if m_abs:
        abs_text = m_abs.group(1)
        body_text = text[m_abs.end():]
        if re.search(r"(?:\$[^$]+\$|\\\[|\\\(|\\begin\{equation)", abs_text):
            raw_hits.append({"rule_id": "en_abs_math", "line": 0, "category": "摘要格式", "severity": "WARN", "match": "math in abstract", "message": "英文摘要中检测到数学公式/符号：摘要应保持纯文本自包含"})
        if re.search(r"(?:\\cite\{|\[\d+\]|\bFigs?\.?\s*\d+|\bTables?\s*\d+)", abs_text):
            raw_hits.append({"rule_id": "en_abs_ref", "line": 0, "category": "摘要格式", "severity": "WARN", "match": "cite/fig/table", "message": "英文摘要中检测到引文序号或图表编号：摘要应自我完整"})
        abs_abbrs = set(re.findall(r"\(([A-Z]{2,8})\)", abs_text))
        for ab in sorted(abs_abbrs):
            occ_in_abs = len(re.findall(rf"\b{re.escape(ab)}\b", abs_text))
            if occ_in_abs < 2:
                raw_hits.append({"rule_id": f"en_abs_abbr_once_{ab}", "line": 0, "category": "摘要格式", "severity": "INFO", "match": ab, "message": f"摘要定义了缩写 ({ab}) 但在摘要中仅出现 {occ_in_abs} 次（摘要内通常仅在出现 ≥2 次时定义）"})
            if f"({ab})" not in body_text and re.search(rf"\b{re.escape(ab)}\b", body_text):
                raw_hits.append({"rule_id": f"en_abbr_redef_{ab}", "line": 0, "category": "缩写独立性", "severity": "WARN", "match": ab, "message": f"摘要定义了缩写 ({ab})，但正文未见重新定义：摘要与正文视为独立模块"})


def scan_chinese_form(text: str, lines: list[str], skip_mask: list[bool], raw_hits: list[dict]) -> None:
    add_regex_hits(lines, ZH_DETERMINISTIC_RULES, raw_hits, skip_mask=skip_mask, flags=0)

    c_math_sp = c_math_tight = 0
    for idx, line in enumerate(lines, 1):
        if skip_mask[idx - 1]:
            continue
        code = strip_comment(line)
        stripped = code.strip()
        if not stripped or stripped.startswith(("\\ckeywords", "\\keywords")):
            continue

        # 1. 统计中文与行内公式 $...$ 间距一致性（只统计，混用才提示）
        c_math_sp += len(re.findall(r"[\u4e00-\u9fff] +\$|\$ +[\u4e00-\u9fff]", code))
        c_math_tight += len(re.findall(r"[\u4e00-\u9fff]\$|\$[\u4e00-\u9fff]", code))

        cleaned = strip_inline_math_and_cmds(stripped)
        # 2. 中文汉字后误用半角英文标点
        for m in re.finditer(r"[\u4e00-\u9fff][,;:?!]|[\u4e00-\u9fff]\.(?!\d)", cleaned):
            raw_hits.append({
                "rule_id": "zh_halfwidth_punct",
                "line": idx,
                "category": "中文标点",
                "severity": "WARN",
                "match": m.group(0),
                "message": "中文汉字后误用半角英文标点：中文正文应使用全角标点（，。；：？！）",
            })
        # 3. 中文全角标点前/后误加多余空格（如 "结果 ，"、"提出， 该"）
        for m in re.finditer(r"[\u4e00-\u9fff]\s+[，。；：！？、]|[，。；：！？、]\s+[\u4e00-\u9fff]", cleaned):
            raw_hits.append({
                "rule_id": "zh_space_around_punct",
                "line": idx,
                "category": "标点空格",
                "severity": "INFO",
                "match": m.group(0),
                "message": "中文全角标点前后不应有空格",
            })
        # 4. 中文正文误用半角英文括号包裹中文内容
        for m in re.finditer(r"\([\u4e00-\u9fff][^()]{0,30}\)", cleaned):
            # 排除开头编号 (1) (2)
            raw_hits.append({
                "rule_id": "zh_halfwidth_paren",
                "line": idx,
                "category": "中文标点",
                "severity": "INFO",
                "match": m.group(0)[:30],
                "message": "中文内容外误用半角括号 '()'，建议使用全角括号 '（）'",
            })

    # 中文与行内公式间距混用（若两侧均出现且少数侧占比 >= 10%，提示统一）
    total_math_adj = c_math_sp + c_math_tight
    if total_math_adj >= 10 and min(c_math_sp, c_math_tight) >= max(3, int(total_math_adj * 0.1)):
        raw_hits.append({
            "rule_id": "zh_math_spacing_mix",
            "line": 0,
            "category": "中英公式间距",
            "severity": "INFO",
            "match": f"加空格({c_math_sp}) vs 紧贴({c_math_tight})",
            "message": f"中文与行内公式之间的空格风格混用（加空格 {c_math_sp} 处 vs 紧贴 {c_math_tight} 处），建议全文统一",
        })

    # 5. 全文级术语译名混用
    term_pairs = [
        ("zh_term_markov", "马尔可夫", "马尔科夫", "同篇混用「马尔可夫」与「马尔科夫」，请全文统一"),
        ("zh_term_lyapunov", "李雅普诺夫", "李亚普诺夫", "同篇混用「李雅普诺夫」与「李亚普诺夫」，请全文统一"),
    ]
    for rule_id, t1, t2, msg in term_pairs:
        c1, c2 = len(re.findall(t1, text)), len(re.findall(t2, text))
        if c1 > 0 and c2 > 0:
            raw_hits.append({"rule_id": rule_id, "line": 0, "category": "术语统一", "severity": "WARN", "match": f"{t1}({c1}) vs {t2}({c2})", "message": msg})

    # 6. 全文级「等」vs「等人」混用
    c_dengren = len(re.findall(r"[A-Za-z]+\s*等人", text))
    c_deng = len(re.findall(r"[A-Za-z]+\s*等(?!人)(?:提出|研究|设计|采用|针对|考虑|结合|构建|讨论|建立|对|在|于)", text))
    if c_dengren > 0 and c_deng > 0:
        raw_hits.append({"rule_id": "zh_cite_deng_mix", "line": 0, "category": "综述一致", "severity": "INFO", "match": f"等人({c_dengren}) vs 等({c_deng})", "message": "综述中同时出现「X 等人」与「X 等」，建议全文统一"})

    # 7. 中文摘要纯形式检查
    m_cabs = re.search(r"\\begin\{cabstract\}(.*?)\\end\{cabstract\}", text, re.DOTALL | re.IGNORECASE)
    if m_cabs:
        cabs = m_cabs.group(1)
        if re.search(r"(?:\\cite[pt]?\{|\[\d+\]|图\s*\d|表\s*\d)", cabs):
            raw_hits.append({"rule_id": "zh_abs_ref", "line": 0, "category": "中文摘要格式", "severity": "WARN", "match": "cite/fig/table", "message": "中文摘要中检测到引文序号或图表编号：摘要应保持纯文本自包含"})
        if re.search(r"(?:\\begin\{equation|\\\[|\$[^$]*=[^$]*\$)", cabs):
            raw_hits.append({"rule_id": "zh_abs_eq", "line": 0, "category": "中文摘要格式", "severity": "WARN", "match": "equation", "message": "中文摘要中检测到数学方程：摘要应避免复杂数学公式"})


def aggregate_findings(raw_hits: list[dict], threshold: int = 3) -> list[dict]:
    """按 rule_id 自动聚合同类命中：<= threshold 逐条展示，> threshold 自动折叠防刷屏。"""
    grouped: dict[str, list[dict]] = defaultdict(list)
    for h in raw_hits:
        grouped[h["rule_id"]].append(h)

    result: list[dict] = []
    for rule_id, items in grouped.items():
        items.sort(key=lambda x: x["line"])
        if len(items) <= threshold:
            for it in items:
                result.append({
                    "rule_id": rule_id,
                    "line": it["line"],
                    "lines": [it["line"]] if it["line"] > 0 else [],
                    "count": 1,
                    "category": it["category"],
                    "severity": it["severity"],
                    "match": it["match"],
                    "message": it["message"],
                })
        else:
            unique_lines = sorted({it["line"] for it in items if it["line"] > 0})
            sample = ", ".join(f"L{n}" for n in unique_lines[:5])
            suffix = f" 等共 {len(items)} 处" if len(unique_lines) > 5 or len(items) > len(unique_lines) else f"（共 {len(items)} 处）"
            result.append({
                "rule_id": rule_id,
                "line": unique_lines[0] if unique_lines else 0,
                "lines": unique_lines,
                "count": len(items),
                "category": items[0]["category"],
                "severity": items[0]["severity"],
                "match": f"{sample}{suffix}" if sample else f"共 {len(items)} 处",
                "message": items[0]["message"],
            })

    result.sort(key=lambda x: (0 if x["severity"] == "WARN" else 1, x["line"], x["category"]))
    return result


def scan_text(
    text: str,
    is_latex: bool,
    lang: str,
    verbose: bool = False,
    check_unused_abbr: bool = True,
) -> tuple[str, list[dict]]:
    effective_lang = detect_language(text) if lang == "auto" else lang
    lines = text.splitlines()
    skip_mask = strip_math_envs_mask(lines) if is_latex else [False] * len(lines)
    raw_hits: list[dict] = []

    if is_latex:
        add_regex_hits(lines, LATEX_DETERMINISTIC_RULES, raw_hits, flags=re.IGNORECASE)
        scan_latex_structure(lines, raw_hits)
        scan_ref_and_cite_spacing(lines, skip_mask, raw_hits, effective_lang)
    scan_case_consistency(lines, skip_mask, raw_hits, effective_lang)
    scan_full_form_after_abbr(text, lines, skip_mask, raw_hits, effective_lang, check_unused_abbr=check_unused_abbr)
    if effective_lang == "zh":
        scan_chinese_form(text, lines, skip_mask, raw_hits)
    else:
        scan_english_form(text, lines, skip_mask, raw_hits)

    if verbose:
        raw_hits.sort(key=lambda x: (0 if x["severity"] == "WARN" else 1, x["line"], x["category"]))
        for h in raw_hits:
            h.setdefault("count", 1)
            h.setdefault("lines", [h["line"]] if h["line"] > 0 else [])
        return effective_lang, raw_hits
    return effective_lang, aggregate_findings(raw_hits, threshold=3)


def collect_tex_files(entry: Path) -> list[Path]:
    """递归收集 LaTeX 主文件在 \\begin{document} 之后引入的正文子文件（防循环，跳过导言区）。"""
    root_dir = entry.resolve().parent
    visited: set[Path] = set()
    ordered: list[Path] = []
    include_rx = re.compile(r"\\(?:input|include|subfile)\{([^}]+)\}")

    def resolve_tex(current_dir: Path, target: str) -> Path | None:
        t = target.strip()
        # TeX 中 \input/\include 默认相对根入口目录解析；未命中时回退到当前子文件目录（兼容 \subfile 等）
        search_dirs = [root_dir] if current_dir == root_dir else [root_dir, current_dir]
        for base_dir in search_dirs:
            cand = (base_dir / t).resolve()
            if cand.is_file():
                return cand
            if not cand.suffix:
                cand_tex = (base_dir / (t + ".tex")).resolve()
                if cand_tex.is_file():
                    return cand_tex
        return None

    def walk(path: Path, is_root: bool) -> None:
        rp = path.resolve()
        if rp in visited or not rp.is_file():
            return
        visited.add(rp)
        ordered.append(rp)
        txt = rp.read_text(encoding="utf-8", errors="ignore")
        # 主文件仅展开 \begin{document} 之后的正文子文件，跳过字体/宏包导言区
        if is_root:
            m_doc = re.search(r"\\begin\{document\}", txt)
            if m_doc:
                txt = txt[m_doc.end():]
        for line in txt.splitlines():
            code = strip_comment(line)
            for m in include_rx.finditer(code):
                child = resolve_tex(rp.parent, m.group(1))
                if child is not None:
                    walk(child, is_root=False)

    walk(entry, is_root=True)
    return ordered


def scan_cross_file_consistency(files: list[Path], lang: str) -> list[dict]:
    """多文件模式下的跨章节一致性检查（术语译名、等/等人、引用与公式间距、跨章重复定义缩写）。"""
    merged_parts: list[str] = []
    for f in files:
        if f.name == "main.tex" or f.name.endswith(("abstract.tex", "denotation.tex")):
            continue
        merged_parts.append(f.read_text(encoding="utf-8", errors="ignore"))
    if not merged_parts:
        return []

    full_text = "\n".join(merged_parts)
    full_lines = full_text.splitlines()
    skip_mask = strip_math_envs_mask(full_lines)
    raw_hits: list[dict] = []

    full_body_for_count = extract_body_for_abbr_count(full_text)

    if lang == "zh":
        for rule_id, t1, t2, msg in [
            ("cross_zh_markov", "马尔可夫", "马尔科夫", "跨章节混用「马尔可夫」与「马尔科夫」，请全篇统一"),
            ("cross_zh_lyapunov", "李雅普诺夫", "李亚普诺夫", "跨章节混用「李雅普诺夫」与「李亚普诺夫」，请全篇统一"),
        ]:
            c1, c2 = len(re.findall(t1, full_text)), len(re.findall(t2, full_text))
            if c1 > 0 and c2 > 0:
                raw_hits.append({"rule_id": rule_id, "line": 0, "category": "跨章术语统一", "severity": "WARN", "match": f"{t1}({c1}) vs {t2}({c2})", "message": msg})
        c_dengren = len(re.findall(r"[A-Za-z]+\s*等人", full_text))
        c_deng = len(re.findall(r"[A-Za-z]+\s*等(?!人)(?:提出|研究|设计|采用|针对|考虑|结合|构建|讨论|建立|对|在|于)", full_text))
        if c_dengren > 0 and c_deng > 0:
            raw_hits.append({"rule_id": "cross_zh_deng", "line": 0, "category": "跨章综述一致", "severity": "INFO", "match": f"等人({c_dengren}) vs 等({c_deng})", "message": "全篇综述同时出现「X 等人」与「X 等」，建议统一"})
        for noun, cmd in [("图", r"\\ref\{"), ("表", r"\\ref\{"), ("式", r"\\eqref\{")]:
            c_none = c_sp = c_tilde = 0
            for idx, line in enumerate(full_lines, 1):
                if skip_mask[idx - 1]:
                    continue
                code = strip_comment(line)
                c_none += len(re.findall(noun + cmd, code))
                c_sp += len(re.findall(noun + r" +" + cmd, code))
                c_tilde += len(re.findall(noun + r"~" + cmd, code))
            used = [(k, v) for k, v in [("无空格", c_none), ("普通空格", c_sp), ("~", c_tilde)] if v > 0]
            if len(used) >= 2:
                desc = " / ".join(f"{k}({v})" for k, v in used)
                raw_hits.append({"rule_id": f"cross_zh_ref_{noun}", "line": 0, "category": "跨章引用格式", "severity": "INFO", "match": f"{noun}引用: {desc}", "message": f"全篇「{noun}」与引用命令之间的间距不统一（{desc}），建议全篇统一"})
        # 跨章重复定义中文缩写 + 全篇仅定义未使用检查
        abbr_locs: dict[str, list[str]] = defaultdict(list)
        for f in files:
            if f.name in ("main.tex",) or f.name.endswith(("abstract.tex", "denotation.tex")):
                continue
            flines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
            fmask = strip_math_envs_mask(flines)
            for idx, line in enumerate(flines, 1):
                if fmask[idx - 1] or is_heading_or_caption(line):
                    continue
                cleaned = strip_inline_math_and_cmds(strip_comment(line))
                for m in ZH_ABBR_DEF_RX.finditer(cleaned):
                    ab = m.group(2)
                    if ab not in IGNORED_ABBRS:
                        abbr_locs[ab].append(f"{f.name}:L{idx}")
        for ab, locs in sorted(abbr_locs.items()):
            distinct_files = {loc.split(":")[0] for loc in locs}
            if len(distinct_files) > 1:
                raw_hits.append({
                    "rule_id": f"cross_zh_abbr_redef_{ab}",
                    "line": 0,
                    "category": "跨章缩写重复定义",
                    "severity": "WARN",
                    "match": f"({ab}) -> {', '.join(locs[:5])}",
                    "message": f"缩写 ({ab}) 在多个章节中被重复定义（{', '.join(locs[:5])}）",
                })
            if count_abbr_occurrences(full_body_for_count, ab) <= 1:
                raw_hits.append({
                    "rule_id": f"cross_zh_abbr_used_once_{ab}",
                    "line": 0,
                    "category": "全篇缩写定义未复用",
                    "severity": "INFO",
                    "match": f"({ab}) 定义于 {locs[0]}，全篇正文仅出现 1 次",
                    "message": f"缩写 ({ab}) 在 {locs[0]} 定义后全篇正文未再使用，若后续不复用建议直接写中文全称、删去括注缩写",
                })
    else:
        # 英文多文件：跨章重复定义 + 全篇仅定义未使用检查
        abbr_locs_en: dict[str, list[str]] = defaultdict(list)
        for f in files:
            if f.name in ("main.tex",) or f.name.endswith(("abstract.tex", "denotation.tex")):
                continue
            flines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
            fmask = strip_math_envs_mask(flines)
            for idx, line in enumerate(flines, 1):
                if fmask[idx - 1] or is_heading_or_caption(line):
                    continue
                cleaned = strip_inline_math_and_cmds(strip_comment(line))
                for m in EN_ABBR_DEF_RX.finditer(cleaned):
                    raw_phrase, ab = m.group(1).strip(), m.group(2).strip()
                    if extract_en_abbr_phrase(raw_phrase, ab):
                        abbr_locs_en[ab].append(f"{f.name}:L{idx}")
        for ab, locs in sorted(abbr_locs_en.items()):
            distinct_files = {loc.split(":")[0] for loc in locs}
            if len(distinct_files) > 1:
                raw_hits.append({
                    "rule_id": f"cross_en_abbr_redef_{ab}",
                    "line": 0,
                    "category": "跨章缩写重复定义",
                    "severity": "WARN",
                    "match": f"({ab}) -> {', '.join(locs[:5])}",
                    "message": f"缩写 ({ab}) 在多个章节中被重复定义（{', '.join(locs[:5])}）",
                })
            if count_abbr_occurrences(full_body_for_count, ab) <= 1:
                raw_hits.append({
                    "rule_id": f"cross_en_abbr_used_once_{ab}",
                    "line": 0,
                    "category": "全篇缩写定义未复用",
                    "severity": "INFO",
                    "match": f"({ab}) 定义于 {locs[0]}，全篇正文仅出现 1 次",
                    "message": f"缩写 ({ab}) 在 {locs[0]} 定义后全篇正文未再使用，若不复用建议删去括注缩写",
                })
    return aggregate_findings(raw_hits, threshold=3)


def main() -> int:
    ap = argparse.ArgumentParser(description="课题组中英文论文初稿「确定性形式」静态自检（自动展开 \\input/\\include 与聚合防刷屏）")
    ap.add_argument("input", help="待检查的 .tex / .md / .txt 文件路径（若为主入口文件将自动展开 \\input/\\include）")
    ap.add_argument("--lang", choices=["auto", "en", "zh"], default="auto", help="稿件语言（默认 auto 自动识别）")
    ap.add_argument("--verbose", action="store_true", help="展开显示全部命中行号（默认同类 >3 处自动聚合）")
    ap.add_argument("--no-follow", action="store_true", help="不递归展开 \\input/\\include 子文件")
    ap.add_argument("--output", help="可选：将 JSON 检查结果写入指定文件")
    ap.add_argument("--latex", action="store_true", help="强制开启 LaTeX 规则检查（.tex 自动开启）")
    args = ap.parse_args()

    p = Path(args.input)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
        return 1

    text = p.read_text(encoding="utf-8", errors="ignore")
    is_latex = args.latex or p.suffix.lower() == ".tex" or "\\begin{" in text
    files = collect_tex_files(p) if (is_latex and not args.no_follow) else [p.resolve()]

    # 单文件模式
    if len(files) <= 1:
        effective_lang, findings = scan_text(text, is_latex, args.lang, verbose=args.verbose)
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps({"file": str(p), "lang": effective_lang, "count": len(findings), "findings": findings}, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"OK: [{effective_lang}] 已写入 {len(findings)} 条检查结果至 {out_p}")
        elif not findings:
            print(f"PASS [{effective_lang}]: 未检测到确定性形式错误 ({p})")
        else:
            print(f"检测到 {len(findings)} 项确定性提示 [{effective_lang}] ({p}):")
            for f in findings:
                loc = f"L{f['line']}" if f["line"] > 0 else "全文"
                print(f"  [{f['severity']}] {loc} ({f['category']}) {f['match']!r} -> {f['message']}")
        return 0

    # 多文件递归模式：逐子文件扫描 + 跨章一致性汇总
    all_reports = []
    total_items = 0
    overall_lang = args.lang
    if overall_lang == "auto":
        combined = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in files)
        overall_lang = detect_language(combined)

    for fp in files:
        ftxt = fp.read_text(encoding="utf-8", errors="ignore")
        flang, ffindings = scan_text(ftxt, True, overall_lang, verbose=args.verbose, check_unused_abbr=False)
        all_reports.append({"file": str(fp), "lang": flang, "count": len(ffindings), "findings": ffindings})
        total_items += len(ffindings)

    cross_findings = scan_cross_file_consistency(files, overall_lang)
    total_items += len(cross_findings)

    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "entry": str(p),
            "lang": overall_lang,
            "files_scanned": len(files),
            "total_count": total_items,
            "reports": all_reports,
            "cross_file_findings": cross_findings,
        }
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK: [{overall_lang}] 已递归扫描 {len(files)} 个文件，共写入 {total_items} 条检查结果至 {out_p}")
    else:
        print(f"已从 {p.name} 自动递归展开并扫描 {len(files)} 个文件 [{overall_lang}]：")
        for rep in all_reports:
            rel_display = rep["file"]
            try:
                rel_display = str(Path(rep["file"]).relative_to(p.resolve().parent))
            except ValueError:
                pass
            if not rep["findings"]:
                print(f"  PASS: {rel_display}")
            else:
                print(f"  [{rep['count']} 项] {rel_display}:")
                for f in rep["findings"]:
                    loc = f"L{f['line']}" if f["line"] > 0 else "全文"
                    print(f"    [{f['severity']}] {loc} ({f['category']}) {f['match']!r} -> {f['message']}")
        if cross_findings:
            print(f"  [跨章节一致性: {len(cross_findings)} 项]:")
            for f in cross_findings:
                print(f"    [{f['severity']}] 全篇 ({f['category']}) {f['match']!r} -> {f['message']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
