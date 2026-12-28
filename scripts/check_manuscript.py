#!/usr/bin/env python3
"""课题组中英文论文初稿「确定性形式」静态自检脚本（纯 Python 标准库，零外部依赖）。

设计边界（薄脚本 + 厚语义审稿）：
- 本脚本只负责 **A 类确定性形式规则**（不依赖上下文语义即可判对错的排版、拼写、标点、术语一致性与摘要结构硬约束），
  所有同类命中自动聚合（默认折叠 >3 处的重复项，可用 --verbose 展开），确保高信噪比、防刷屏。
- 凡依赖上下文语义的问题（如 `=` 是定义还是推导赋值、程度词是否有量化支撑、段落逻辑与翻译腔、文献是否流水账、
  公式叙事是否连贯、Remark 是否有实质新信息），一律交由 Agent 结合 references/ 完成语义审稿，不写脆弱正则。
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

# 中文 A 类确定性规则：(rule_id, regex, category, severity, message)
ZH_DETERMINISTIC_RULES = [
    ("zh_colloquial_hard", r"非常优秀|极其完美|十分出色|一下子就能", "口语/夸张硬错", "WARN", "禁用情绪化或口语表达，请改为客观严谨的学术表述"),
    ("zh_first_person_I", r"(?:我认为|我觉得|我提出|我设计|笔者认为|笔者觉得|我们觉得)", "人称硬规范", "WARN", "禁用第一人称单数或口语主语，请统一使用「本文」「本章」或客观表述"),
]

# 中英文通用 LaTeX A 类纯形式排版规则
LATEX_DETERMINISTIC_RULES = [
    ("latex_diag_upright", r"(?<!\\mathrm\{)(?<!\\hbox\{)(?<!\\text\{)(?<!\\operatorname\{)\\diag\b|(?<!\\)(?<![A-Za-z])diag\s*\{", "LaTeX排版", "INFO", "对角矩阵 diag 应设为正体：建议 \\mathrm{diag}\\{...\\} 或 \\hbox{diag}\\{...\\}"),
    ("latex_range_dash", r"(?:Figs?\.~?\d+\s*-\s*\d+|\(\d+\)\s*-\s*\(\d+\)|\b(?:eqs?|equations?)\.?~?\(\d+\)\s*-\s*\(\d+\))", "LaTeX排版", "INFO", "编号范围疑似误用单横线 '-'：LaTeX 范围连接应使用双横线 '--'"),
    ("latex_comma_cdots", r",\s*\\cdots\s*,", "LaTeX排版", "INFO", "逗号分隔序列应使用偏下省略号 \\ldots 而非居中省略号 \\cdots"),
]


def detect_language(text: str) -> str:
    plain = re.sub(r"\\[A-Za-z]+", " ", text)
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", plain))
    en_words = len(re.findall(r"[A-Za-z]{2,}", plain))
    return "zh" if zh_chars >= 6 and zh_chars * 2 >= en_words else "en"


def strip_inline_math_and_cmds(line: str) -> str:
    """剥离行内公式与常见 LaTeX 命令参数，避免中文标点检测误报。"""
    s = re.sub(r"\$[^$]*\$", " MATH ", line)
    s = re.sub(
        r"\\(?:cite|citep|citet|ref|eqref|label|includegraphics|bicaption|caption|definecolor|newcommand|bibliographystyle|bibliography|documentclass)\*?(?:\[[^\]]*\])?\{[^}]*\}",
        " CMD ",
        s,
    )
    return s


def add_regex_hits(lines: list[str], rules: list[tuple], raw_hits: list[dict], flags: int = 0) -> None:
    for rule_id, pat, category, severity, msg in rules:
        rx = re.compile(pat, flags)
        for idx, line in enumerate(lines, 1):
            if line.lstrip().startswith("%"):
                continue
            for m in rx.finditer(line):
                raw_hits.append({
                    "rule_id": rule_id,
                    "line": idx,
                    "category": category,
                    "severity": severity,
                    "match": m.group(0)[:60],
                    "message": msg,
                })


def scan_latex_structure(lines: list[str], raw_hits: list[dict]) -> None:
    """仅检查确定性的 LaTeX 源码结构排版问题（不猜测语义铺垫）。"""
    prev_blank = False
    prev_nonempty = ""
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            prev_blank = True
            continue
        if stripped.startswith("%"):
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

        prev_blank = False
        prev_nonempty = stripped


def scan_english_form(text: str, lines: list[str], raw_hits: list[dict]) -> None:
    add_regex_hits(lines, EN_DETERMINISTIC_RULES, raw_hits, flags=re.IGNORECASE)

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


def scan_chinese_form(text: str, lines: list[str], raw_hits: list[dict]) -> None:
    add_regex_hits(lines, ZH_DETERMINISTIC_RULES, raw_hits, flags=0)

    # 中文汉字后误用半角英文标点
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("%") or stripped.startswith(("\\ckeywords", "\\keywords")):
            continue
        cleaned = strip_inline_math_and_cmds(stripped)
        for m in re.finditer(r"[\u4e00-\u9fff][,;:?!]|[\u4e00-\u9fff]\.(?!\d)", cleaned):
            raw_hits.append({
                "rule_id": "zh_halfwidth_punct",
                "line": idx,
                "category": "中文标点",
                "severity": "WARN",
                "match": m.group(0),
                "message": "中文汉字后误用半角英文标点：中文正文应使用全角标点（，。；：？！）",
            })

    # 全文级术语译名混用检查
    term_pairs = [
        ("zh_term_markov", "马尔可夫", "马尔科夫", "同篇混用「马尔可夫」与「马尔科夫」，请全文统一"),
        ("zh_term_lyapunov", "李雅普诺夫", "李亚普诺夫", "同篇混用「李雅普诺夫」与「李亚普诺夫」，请全文统一"),
    ]
    for rule_id, t1, t2, msg in term_pairs:
        c1, c2 = len(re.findall(t1, text)), len(re.findall(t2, text))
        if c1 > 0 and c2 > 0:
            raw_hits.append({"rule_id": rule_id, "line": 0, "category": "术语统一", "severity": "WARN", "match": f"{t1}({c1}) vs {t2}({c2})", "message": msg})

    # 全文级「等」vs「等人」混用检查
    c_dengren = len(re.findall(r"[A-Za-z]+\s*等人", text))
    c_deng = len(re.findall(r"[A-Za-z]+\s*等(?!人)(?:提出|研究|设计|采用|针对|考虑|结合|构建|讨论|建立|对|在|于)", text))
    if c_dengren > 0 and c_deng > 0:
        raw_hits.append({"rule_id": "zh_cite_deng_mix", "line": 0, "category": "综述一致", "severity": "INFO", "match": f"等人({c_dengren}) vs 等({c_deng})", "message": "综述中同时出现「X 等人」与「X 等」，建议全文统一"})

    # 中文摘要纯形式检查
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


def scan_text(text: str, is_latex: bool, lang: str, verbose: bool = False) -> tuple[str, list[dict]]:
    effective_lang = detect_language(text) if lang == "auto" else lang
    lines = text.splitlines()
    raw_hits: list[dict] = []

    if is_latex:
        add_regex_hits(lines, LATEX_DETERMINISTIC_RULES, raw_hits, flags=re.IGNORECASE)
        scan_latex_structure(lines, raw_hits)
    if effective_lang == "zh":
        scan_chinese_form(text, lines, raw_hits)
    else:
        scan_english_form(text, lines, raw_hits)

    if verbose:
        raw_hits.sort(key=lambda x: (0 if x["severity"] == "WARN" else 1, x["line"], x["category"]))
        for h in raw_hits:
            h.setdefault("count", 1)
            h.setdefault("lines", [h["line"]] if h["line"] > 0 else [])
        return effective_lang, raw_hits
    return effective_lang, aggregate_findings(raw_hits, threshold=3)


def main() -> int:
    ap = argparse.ArgumentParser(description="课题组中英文论文初稿「确定性形式」静态自检（自动聚合防刷屏）")
    ap.add_argument("input", help="待检查的 .tex / .md / .txt 文件路径")
    ap.add_argument("--lang", choices=["auto", "en", "zh"], default="auto", help="稿件语言（默认 auto 自动识别）")
    ap.add_argument("--verbose", action="store_true", help="展开显示全部命中行号（默认同类 >3 处自动聚合）")
    ap.add_argument("--output", help="可选：将 JSON 检查结果写入指定文件")
    ap.add_argument("--latex", action="store_true", help="强制开启 LaTeX 规则检查（.tex 自动开启）")
    args = ap.parse_args()

    p = Path(args.input)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
        return 1

    text = p.read_text(encoding="utf-8", errors="ignore")
    is_latex = args.latex or p.suffix.lower() == ".tex" or "\\begin{" in text
    effective_lang, findings = scan_text(text, is_latex, args.lang, verbose=args.verbose)

    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps({"file": str(p), "lang": effective_lang, "count": len(findings), "findings": findings}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK: [{effective_lang}] 已写入 {len(findings)} 条检查结果至 {out_p}")
    else:
        if not findings:
            print(f"PASS [{effective_lang}]: 未检测到确定性形式错误 ({p})")
        else:
            print(f"检测到 {len(findings)} 项确定性提示 [{effective_lang}] ({p}):")
            for f in findings:
                loc = f"L{f['line']}" if f["line"] > 0 else "全文"
                print(f"  [{f['severity']}] {loc} ({f['category']}) {f['match']!r} -> {f['message']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
