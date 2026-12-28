#!/usr/bin/env python3
"""课题组中英文论文初稿轻量静态自检脚本（纯 Python 标准库，零外部依赖）。

支持自动识别英文/中文稿件（或通过 --lang en|zh 手动指定），用于提交导师审阅前的快速初筛：
- 英文模式：夸张词、空泛 AI 腔、禁用 I / 分析类 We、冗余连接词、中式搭配、文献流水账、摘要规范、缩写独立性、LaTeX 排版
- 中文模式：汉字后误用半角英文标点、夸张/口语/中文 AI 腔、第一人称单数、术语译名与「等/等人」混用、中文摘要规范、LaTeX 数学排版
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BANNED_HYPE_EN = [
    (r"\bvery\s+excellent\b", "禁用夸张词 'very excellent'：请改为具体性能指标或在何条件下的对比结果"),
    (r"\bexcellent\b", "警惕情感词 'excellent'：学术表述应准确克制，建议替换为客观数据或技术描述"),
    (r"\bperfectly\s+(solves?|eliminates?|guarantees?|handles?|achieves?)\b", "禁用绝对化表达 'perfectly ...'：如改为 'establishes a sufficient condition' 或给出具体界"),
    (r"\bcompletely\s+novel\b", "禁用 'completely novel'：'novel' 不加程度副词修饰，请直接说明具体技术差异"),
    (r"\bvery\s+novel\b", "禁用 'very novel'：'novel' 不加程度副词修饰"),
    (r"\bcompletely\s+solves?\b", "警惕绝对词 'completely'：请明确适用条件与假设边界"),
    (r"\bsignificantly\s+improves?\b", "警惕 'significantly improves'：必须补充真实量化对比数据或百分比"),
    (r"\bsignificant\s+advantages?\b", "警惕 'significant advantages'：请以具体指标、条件或对比数据支撑"),
    (r"\bhuge\s+difficult(?:y|ies)\b", "禁用夸张词 'huge difficulty'：建议改为 'main difficulty' 或 'non-trivial challenge'"),
    (r"\bless\s+conservative\b", "提示 'less conservative'：请核对是否已附充分条件、可行域或对比仿真证据"),
]

AI_CLICHES_EN = [
    (r"\bin the ever-evolving landscape\b", "空泛 AI 腔：无新增技术信息，建议直接删改进入具体问题"),
    (r"\bit is of paramount importance\b", "空泛 AI 腔：建议直接交代具体工程或理论原因"),
    (r"\bthis groundbreaking work\b", "空泛 AI 腔且过度夸大：建议改为客观陈述具体技术贡献"),
    (r"\bit is worth emphasizing that\b", "警惕空泛 AI 腔：若后文无新增必要信息，建议删去修饰壳"),
    (r"\bpaves the way for\b", "警惕空泛 AI 腔：建议具体说明后续可扩展的技术问题"),
]

STYLE_CHECKS_EN = [
    (r"\bWe\s+analy[sz]e\b", "建议避免 'We analyze'：分析类表述改用客观主语或被动语态"),
    (r"\bI\s+(propose|derive|present|show|prove|consider|develop|analyze|study|obtain|compare)\b", "禁用第一人称单数 'I'：论文为团队合作成果，请改用 'We' 或客观语态"),
    (r"\bBecause\b[^.\n]{0,180}\btherefore\b", "逻辑连接冗余 'Because ... therefore'：保留其一或拆分为两个清晰句子"),
    (r"\bAlthough\b[^.\n]{0,180}\bbut\b", "逻辑连接冗余 'Although ... but'：英文中不可同时使用"),
    (r"\bIn\s*\[\d+\][,;]\s*(a|another|the)\s+(new\s+)?(method|approach|scheme)\s+was\s+(proposed|developed|presented)", "疑似文献流水账：请按问题、方法或约束分类归纳并提炼共性局限"),
    (r"\bwell\s+proposed\b", "中式搭配 'well proposed'：建议直接写 'proposed' 或 'developed'"),
    (r"\bwe\s+devote\s+to\b", "语法不地道 'we devote to'：建议改为 'we focus on' 或 'we devote our efforts to'"),
    (r"\bto\s+be\s+called\s+as\b", "冗余表达 'to be called as'：建议改为 'referred to as' 或 'called'"),
    (r"\bdifficultly\s+solved\b", "中式搭配 'difficultly solved'：建议改为 'difficult to solve'"),
    (r"\bliner\s+matrix\s+inequalit", "疑似拼写错误 'liner'：应为 'linear matrix inequalit...'"),
    (r"\bconsiderable\s+(?:interests|methods|approaches|papers|works|results|studies|difficulties|challenges|problems|systems|schemes|algorithms)\b", "语法提示：'considerable' 仅修饰不可数名词（如 considerable interest/attention），不可修饰可数复数名词"),
    (r"\ba\s+set\s+of\s+[a-z0-9-]+\s+(?:are|were|have)\b", "主谓一致提示：'a set of + 复数名词' 作主语时谓语动词通常用单数（is/was/has）"),
]

BANNED_HYPE_ZH = [
    (r"非常优秀|极其完美|十分出色|完美解决了?", "夸张/情绪化表达：请替换为具体理论条件或量化指标"),
    (r"大大提高|大大降低|大幅度提升|显著提升|显著降低", "警惕无量化支撑的程度修饰：请补充具体数值、百分比或对比结果"),
    (r"一大突破|里程碑式的|革命性的|前所未有的", "警惕过度夸大：建议客观描述相比现有工作的具体技术差异"),
    (r"巧妙地提出|巧妙地设计|巧妙地构造", "偏主观修饰：学术表述应克制，建议直接说明构造方法及解决的难点"),
    (r"一下子就能|很明显可以看出|显然可以看出", "偏口语或跳步表述：请给出具体曲线数值、边界与理论呼应"),
]

AI_CLICHES_ZH = [
    (r"宏大议题中|日新月异的蓬勃发展|开辟了崭新的道路|展现出前所未有的潜力", "空泛中文 AI 腔：无新增技术信息，建议直接切入具体控制对象与工程约束"),
]

STYLE_CHECKS_ZH = [
    (r"(?:我认为|我觉得|我提出|我设计|笔者认为|笔者觉得)", "禁用第一人称单数或主观口语：请统一使用「本文」「本章」或客观表述"),
    (r"我们觉得|我们认为", "偏口语化主观表达：建议改为「本文」「由此可见」或客观陈述"),
]

LATEX_SHARED_CHECKS = [
    (r"(?<!\\mathrm\{)(?<!\\hbox\{)(?<!\\text\{)(?<!\\operatorname\{)\\diag\b|(?<!\\)(?<![A-Za-z])diag\s*\{", "疑似未将 diag 设为正体：请使用 \\mathrm{diag}\\{...\\} 或 \\hbox{diag}\\{...\\}"),
    (r"(?:Figs?\.~?\d+\s*-\s*\d+|\(\d+\)\s*-\s*\(\d+\)|\b(?:eqs?|equations?)\.?~?\(\d+\)\s*-\s*\(\d+\))", "编号范围疑似误用单横线 '-'：LaTeX 中范围连接应使用双横线 '--'"),
    (r"(?<!the\s)(?<!of\s)\b(?:let|denote|define)\b[^.,;:\n$]{0,35}\$[A-Za-z\\][A-Za-z0-9_^{}\\]*\s*=\s*(?!\s*=)", "定义关键词后疑似使用 '=' 而非 '\\triangleq'：请核对是新定义（用 \\triangleq）还是赋值（用 =）"),
]


def detect_language(text: str) -> str:
    plain = re.sub(r"\\[A-Za-z]+", " ", text)
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", plain))
    en_words = len(re.findall(r"[A-Za-z]{2,}", plain))
    return "zh" if zh_chars >= 6 and zh_chars * 2 >= en_words else "en"


def strip_inline_math_and_cmds(line: str) -> str:
    """粗略剥离行内公式与常见 LaTeX 命令参数，减少中文标点检测误报。"""
    s = re.sub(r"\$[^$]*\$", " MATH ", line)
    s = re.sub(r"\\(?:cite|citep|citet|ref|eqref|label|includegraphics|bicaption|caption|definecolor|newcommand|bibliographystyle|bibliography|documentclass)\*?(?:\[[^\]]*\])?\{[^}]*\}", " CMD ", s)
    return s


def scan_common_latex(text: str, lines: list[str], findings: list[dict], lang: str) -> None:
    for pat, msg in LATEX_SHARED_CHECKS:
        rx = re.compile(pat, re.IGNORECASE)
        for idx, line in enumerate(lines, 1):
            if line.lstrip().startswith("%"):
                continue
            for m in rx.finditer(line):
                findings.append({"line": idx, "category": "LaTeX排版", "severity": "INFO", "match": m.group(0)[:80], "message": msg})

    prev_blank = False
    prev_nonempty = ""
    blank_before_eq_lines: list[int] = []
    blank_breaks_sentence_lines: list[int] = []

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            prev_blank = True
            continue
        if stripped.startswith("%"):
            continue

        if re.search(r",\s*\\cdots\s*,", stripped):
            findings.append({
                "line": idx,
                "category": "LaTeX排版",
                "severity": "INFO",
                "match": ", \\cdots ,",
                "message": "逗号分隔序列应使用偏下省略号 \\ldots 而非居中省略号 \\cdots",
            })

        is_display_eq = bool(re.match(r"^(?:\\begin\{(?:equation|align|gather|eqnarray)\*?\}|\$\$)", stripped))
        is_inline_math_start = bool(re.match(r"^\$[^$]+\$", stripped))

        if is_display_eq or is_inline_math_start:
            prev_is_end_eq = bool(re.search(r"\\end\{(?:equation|align|gather|eqnarray)\*?\}\s*$", prev_nonempty))
            prev_is_heading = bool(re.match(r"^\\(?:chapter|section|subsection|subsubsection|paragraph)\b", prev_nonempty))

            if is_display_eq and prev_is_end_eq:
                findings.append({
                    "line": idx,
                    "category": "公式叙事",
                    "severity": "WARN",
                    "match": stripped[:50],
                    "message": "两个行间公式环境之间缺少文字衔接（如「其中，」或推导说明）",
                })
            elif prev_is_heading:
                findings.append({
                    "line": idx,
                    "category": "公式叙事",
                    "severity": "WARN",
                    "match": stripped[:50],
                    "message": "标题后直接出现数学公式/符号，缺少文字铺垫",
                })
            elif prev_blank and is_inline_math_start:
                if prev_nonempty.endswith(("，", ",", "、", "：", ":")):
                    blank_breaks_sentence_lines.append(idx)
                else:
                    findings.append({
                        "line": idx,
                        "category": "公式叙事",
                        "severity": "WARN",
                        "match": stripped[:50],
                        "message": "新自然段直接以数学符号开头：请改用文字引导（若属前式续接，请删去空行并加「其中，」）",
                    })
            elif prev_blank and is_display_eq:
                blank_before_eq_lines.append(idx)

        # 中文定义词检查：排除“由/根据/按……的定义”回指，且不跨越逗号/句号/分号/冒号
        if lang == "zh" and re.search(r"(?<![的])(?:定义|记为|记作|令)[^，。；：,:;\n$]{0,20}\$[A-Za-z\\][A-Za-z0-9_^{}\\]*\s*=\s*(?!\s*=)", stripped):
            findings.append({
                "line": idx,
                "category": "LaTeX排版",
                "severity": "INFO",
                "match": stripped[:60],
                "message": "中文定义关键词后疑似使用 '=' 而非 '\\triangleq'：请核对是新定义（用 \\triangleq）还是赋值（用 =）",
            })

        prev_blank = False
        prev_nonempty = stripped

    if blank_breaks_sentence_lines:
        sample = ", ".join(f"L{n}" for n in blank_breaks_sentence_lines[:8])
        more = f" 等共 {len(blank_breaks_sentence_lines)} 处" if len(blank_breaks_sentence_lines) > 8 else ""
        findings.append({
            "line": blank_breaks_sentence_lines[0],
            "category": "LaTeX排版",
            "severity": "WARN",
            "match": f"{sample}{more}",
            "message": "逗号/冒号后存在多余空行再接行内公式，LaTeX 会将半句话硬拆为两个自然段并产生首行缩进",
        })

    if blank_before_eq_lines:
        sample = ", ".join(f"L{n}" for n in blank_before_eq_lines[:8])
        more = f" 等共 {len(blank_before_eq_lines)} 处" if len(blank_before_eq_lines) > 8 else ""
        findings.append({
            "line": blank_before_eq_lines[0],
            "category": "LaTeX排版",
            "severity": "INFO",
            "match": f"{sample}{more}",
            "message": "引导文字与行间公式之间存在空行（共 "
            + str(len(blank_before_eq_lines))
            + " 处）：LaTeX 会按换段处理，可能增大公式上方间距或导致分页时公式被孤立至页首；建议删去空行（可用 % 注释分隔）",
        })


def scan_english(text: str, lines: list[str], is_latex: bool, findings: list[dict]) -> None:
    def add_hits(patterns, category, severity):
        for pat, msg in patterns:
            rx = re.compile(pat, re.IGNORECASE)
            for idx, line in enumerate(lines, 1):
                if line.lstrip().startswith("%"):
                    continue
                for m in rx.finditer(line):
                    findings.append({"line": idx, "category": category, "severity": severity, "match": m.group(0)[:80], "message": msg})

    add_hits(BANNED_HYPE_EN, "夸张/绝对表达", "WARN")
    add_hits(AI_CLICHES_EN, "AI腔风险", "WARN")
    add_hits(STYLE_CHECKS_EN, "语态/逻辑/表达", "INFO")

    if is_latex:
        bib_count = len(re.findall(r"\\bibitem\b", text))
        if 0 < bib_count < 20:
            findings.append({
                "line": 0,
                "category": "参考文献",
                "severity": "INFO",
                "match": f"{bib_count} bibitems",
                "message": f"检测到 {bib_count} 条 \\bibitem；常规初稿建议 20–30 篇优质期刊文献（以目标期刊要求为准）",
            })

    m_abs = re.search(r"\\begin\{(?:abstract|eabstract)\}(.*?)\\end\{(?:abstract|eabstract)\}", text, re.DOTALL | re.IGNORECASE)
    if m_abs:
        abs_text = m_abs.group(1)
        body_text = text[m_abs.end():]
        if re.search(r"(?:\$[^$]+\$|\\\[|\\\(|\\begin\{equation)", abs_text):
            findings.append({"line": 0, "category": "摘要规范", "severity": "WARN", "match": "math in abstract", "message": "摘要中检测到数学公式/符号：摘要应保持纯文本自包含，尽量避免数学公式与符号"})
        if re.search(r"(?:\\cite\{|\[\d+\]|\bFigs?\.?\s*\d+|\bTables?\s*\d+)", abs_text):
            findings.append({"line": 0, "category": "摘要规范", "severity": "WARN", "match": "cite/fig/table in abstract", "message": "摘要中检测到引文序号或图表编号：摘要应自我完整，不放引文号与图表号"})
        if re.search(r"\b(?:we|our)\b", abs_text, re.IGNORECASE):
            findings.append({"line": 0, "category": "摘要规范", "severity": "INFO", "match": "first person in abstract", "message": "摘要中出现第一人称 (we/our)：建议统一使用第三人称（This article / This paper），不混用人称"})
        abs_abbrs = set(re.findall(r"\(([A-Z]{2,8})\)", abs_text))
        for ab in sorted(abs_abbrs):
            occ_in_abs = len(re.findall(rf"\b{re.escape(ab)}\b", abs_text))
            if occ_in_abs < 2:
                findings.append({"line": 0, "category": "摘要规范", "severity": "INFO", "match": ab, "message": f"摘要定义了缩写 ({ab}) 但后续在摘要中未再次使用（仅出现 {occ_in_abs} 次）：摘要中仅在出现 ≥2 次时才建议定义缩写"})
            if f"({ab})" not in body_text and re.search(rf"\b{re.escape(ab)}\b", body_text):
                findings.append({"line": 0, "category": "缩写独立性", "severity": "WARN", "match": ab, "message": f"摘要定义了缩写 ({ab})，但正文未见重新定义：摘要与正文视为独立模块，正文首次出现须重新定义"})


def scan_chinese(text: str, lines: list[str], is_latex: bool, findings: list[dict]) -> None:
    def add_hits(patterns, category, severity):
        for pat, msg in patterns:
            rx = re.compile(pat)
            for idx, line in enumerate(lines, 1):
                if line.lstrip().startswith("%"):
                    continue
                for m in rx.finditer(line):
                    findings.append({"line": idx, "category": category, "severity": severity, "match": m.group(0)[:80], "message": msg})

    add_hits(BANNED_HYPE_ZH, "夸张/口语表达", "WARN")
    add_hits(AI_CLICHES_ZH, "中文AI腔风险", "WARN")
    add_hits(STYLE_CHECKS_ZH, "人称/学术语态", "INFO")

    # 中文正文混用半角英文标点检查
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("%") or stripped.startswith("\\ckeywords") or stripped.startswith("\\keywords"):
            continue
        cleaned = strip_inline_math_and_cmds(stripped)
        for m in re.finditer(r"[\u4e00-\u9fff][,;:?!]|[\u4e00-\u9fff]\.(?!\d)", cleaned):
            findings.append({
                "line": idx,
                "category": "中文标点",
                "severity": "WARN",
                "match": m.group(0),
                "message": "中文汉字后疑似误用半角英文标点：中文正文应统一使用全角标点（，。；：？！）",
            })

    # 术语译名一致性检查（全文级）
    term_pairs = [
        ("马尔可夫", "马尔科夫", "术语译名混用：同篇混用「马尔可夫」与「马尔科夫」，请全文统一"),
        ("李雅普诺夫", "李亚普诺夫", "术语译名混用：同篇混用「李雅普诺夫」与「李亚普诺夫」，请全文统一"),
    ]
    for t1, t2, msg in term_pairs:
        c1, c2 = len(re.findall(t1, text)), len(re.findall(t2, text))
        if c1 > 0 and c2 > 0:
            findings.append({"line": 0, "category": "术语统一", "severity": "WARN", "match": f"{t1}({c1}) vs {t2}({c2})", "message": msg})

    # 「等」vs「等人」综述写法一致性检查
    c_dengren = len(re.findall(r"[A-Za-z]+\s*等人", text))
    c_deng = len(re.findall(r"[A-Za-z]+\s*等(?!人)(?:提出|研究|设计|采用|针对|考虑|结合|构建|讨论|建立|对|在|于)", text))
    if c_dengren > 0 and c_deng > 0:
        findings.append({
            "line": 0,
            "category": "综述规范",
            "severity": "INFO",
            "match": f"等人({c_dengren}) vs 等({c_deng})",
            "message": "综述中同时出现「X 等人」与「X 等」，建议全文统一为一种写法",
        })

    # 中文摘要纯文本检查
    m_cabs = re.search(r"\\begin\{cabstract\}(.*?)\\end\{cabstract\}", text, re.DOTALL | re.IGNORECASE)
    if m_cabs:
        cabs = m_cabs.group(1)
        if re.search(r"(?:\\cite[pt]?\{|\[\d+\]|图\s*\d|表\s*\d)", cabs):
            findings.append({"line": 0, "category": "中文摘要规范", "severity": "WARN", "match": "cite/fig/table in cabstract", "message": "中文摘要中检测到引文序号或图表编号：摘要应保持纯文本自包含"})
        # 允许常见指标如 $H_\infty$，仅对复杂公式环境或等号公式提示
        if re.search(r"(?:\\begin\{equation|\\\[|\$[^$]*=[^$]*\$)", cabs):
            findings.append({"line": 0, "category": "中文摘要规范", "severity": "WARN", "match": "equation in cabstract", "message": "中文摘要中检测到数学方程：摘要应尽量避免复杂数学公式"})

    # 同步检查中文学位论文中附带的英文摘要（若在同一文件中）
    if re.search(r"\\begin\{eabstract\}", text, re.IGNORECASE):
        m_eabs = re.search(r"\\begin\{eabstract\}(.*?)\\end\{eabstract\}", text, re.DOTALL | re.IGNORECASE)
        if m_eabs and re.search(r"\b(?:we|our)\b", m_eabs.group(1), re.IGNORECASE):
            findings.append({"line": 0, "category": "英文摘要规范", "severity": "INFO", "match": "first person in eabstract", "message": "英文摘要中出现第一人称 (we/our)：建议统一使用第三人称"})


def scan_text(text: str, is_latex: bool, lang: str) -> tuple[str, list[dict]]:
    effective_lang = detect_language(text) if lang == "auto" else lang
    lines = text.splitlines()
    findings: list[dict] = []

    if is_latex:
        scan_common_latex(text, lines, findings, effective_lang)
    if effective_lang == "zh":
        scan_chinese(text, lines, is_latex, findings)
    else:
        scan_english(text, lines, is_latex, findings)

    findings.sort(key=lambda x: (x["line"], x["category"]))
    return effective_lang, findings


def main() -> int:
    ap = argparse.ArgumentParser(description="课题组中英文论文初稿静态规范自检")
    ap.add_argument("input", help="待检查的 .tex / .md / .txt 文件路径")
    ap.add_argument("--lang", choices=["auto", "en", "zh"], default="auto", help="稿件语言（默认 auto 自动识别）")
    ap.add_argument("--output", help="可选：将 JSON 检查结果写入指定文件")
    ap.add_argument("--latex", action="store_true", help="强制开启 LaTeX 规则检查（.tex 自动开启）")
    args = ap.parse_args()

    p = Path(args.input)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
        return 1

    text = p.read_text(encoding="utf-8", errors="ignore")
    is_latex = args.latex or p.suffix.lower() == ".tex" or "\\begin{" in text
    effective_lang, findings = scan_text(text, is_latex, args.lang)

    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps({"file": str(p), "lang": effective_lang, "count": len(findings), "findings": findings}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK: [{effective_lang}] 已写入 {len(findings)} 条检查结果至 {out_p}")
    else:
        if not findings:
            print(f"PASS [{effective_lang}]: 未检测到预设风险 ({p})")
        else:
            print(f"检测到 {len(findings)} 条提示 [{effective_lang}] ({p}):")
            for f in findings:
                loc = f"L{f['line']}" if f["line"] > 0 else "全文"
                print(f"  [{f['severity']}] {loc} ({f['category']}) {f['match']!r} -> {f['message']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
