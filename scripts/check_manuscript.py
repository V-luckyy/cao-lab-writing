#!/usr/bin/env python3
"""课题组英文论文初稿轻量静态自检脚本（纯 Python 标准库，零外部依赖）。

用于提交导师审阅前的快速初筛，自动检测：
- 夸张情感词与无证据绝对化表述
- 常见空泛 AI 润色套话
- 禁用第一人称单数 I、分析类 We、冗余连接词与中式高频误用
- 文献综述流水账高风险模式
- LaTeX 数学排版（diag 正体、定义符 \triangleq、省略号位置、范围短横线、段首孤立公式）
- 摘要与正文缩写独立性检查
- 参考文献条目数提示
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BANNED_HYPE = [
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

AI_CLICHES = [
    (r"\bin the ever-evolving landscape\b", "空泛 AI 腔：无新增技术信息，建议直接删改进入具体问题"),
    (r"\bit is of paramount importance\b", "空泛 AI 腔：建议直接交代具体工程或理论原因"),
    (r"\bthis groundbreaking work\b", "空泛 AI 腔且过度夸大：建议改为客观陈述具体技术贡献"),
    (r"\bit is worth emphasizing that\b", "警惕空泛 AI 腔：若后文无新增必要信息，建议删去修饰壳"),
    (r"\bpaves the way for\b", "警惕空泛 AI 腔：建议具体说明后续可扩展的技术问题"),
]

STYLE_CHECKS = [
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

LATEX_CHECKS = [
    (r"(?<!\\mathrm\{)(?<!\\hbox\{)(?<!\\text\{)(?<!\\operatorname\{)\\diag\b|(?<!\\)(?<![A-Za-z])diag\s*\{", "疑似未将 diag 设为正体：请使用 \\mathrm{diag}\\{...\\} 或 \\hbox{diag}\\{...\\}"),
    (r"(?:Figs?\.~?\d+\s*-\s*\d+|\(\d+\)\s*-\s*\(\d+\)|\b(?:eqs?|equations?)\.?~?\(\d+\)\s*-\s*\(\d+\))", "编号范围疑似误用单横线 '-'：LaTeX 中范围连接应使用双横线 '--'"),
    (r"(?:\b(?:let|denote|define|where)\b[^.\n$;]{0,40}\$[A-Za-z\\][A-Za-z0-9_^{}\\]*\s*=\s*(?!\s*=))", "定义关键词后疑似使用 '=' 而非 '\\triangleq'：请人工核对是新定义（用 \\triangleq）还是赋值（用 =）"),
]


def scan_text(text: str, is_latex: bool) -> list[dict]:
    findings: list[dict] = []
    lines = text.splitlines()

    def add_hits(patterns, category, severity):
        for pat, msg in patterns:
            rx = re.compile(pat, re.IGNORECASE)
            for idx, line in enumerate(lines, 1):
                if line.lstrip().startswith("%"):
                    continue
                for m in rx.finditer(line):
                    findings.append({
                        "line": idx,
                        "category": category,
                        "severity": severity,
                        "match": m.group(0)[:80],
                        "message": msg,
                    })

    add_hits(BANNED_HYPE, "夸张/绝对表达", "WARN")
    add_hits(AI_CLICHES, "AI腔风险", "WARN")
    add_hits(STYLE_CHECKS, "语态/逻辑/表达", "INFO")

    if is_latex:
        add_hits(LATEX_CHECKS, "LaTeX排版", "INFO")
        prev_blank = True
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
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
            # 检测空行后直接以公式环境或行内公式作为段首
            if prev_blank and re.match(r"^(?:\\begin\{(?:equation|align|gather|eqnarray)\*?\}|\$\$|\$[^$]+\$)", stripped):
                findings.append({
                    "line": idx,
                    "category": "公式叙事",
                    "severity": "WARN",
                    "match": stripped[:50],
                    "message": "疑似以数学公式或符号直接作为自然段段首：请在公式前添加文字铺垫",
                })
            prev_blank = (stripped == "")

        bib_count = len(re.findall(r"\\bibitem\b", text))
        if bib_count > 0 and bib_count < 20:
            findings.append({
                "line": 0,
                "category": "参考文献",
                "severity": "INFO",
                "match": f"{bib_count} bibitems",
                "message": f"检测到 {bib_count} 条 \\bibitem；常规初稿建议 20–30 篇优质期刊文献（以目标期刊要求为准）",
            })

    # 摘要合规性检查（纯文本、第三人称、缩写频次及与正文独立性）
    m_abs = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, re.DOTALL | re.IGNORECASE)
    if m_abs:
        abs_text = m_abs.group(1)
        body_text = text[m_abs.end():]
        if re.search(r"(?:\$[^$]+\$|\\\[|\\\(|\\begin\{equation)", abs_text):
            findings.append({
                "line": 0,
                "category": "摘要规范",
                "severity": "WARN",
                "match": "math in abstract",
                "message": "摘要中检测到数学公式/符号：摘要应保持纯文本自包含，尽量避免数学公式与符号",
            })
        if re.search(r"(?:\\cite\{|\[\d+\]|\bFigs?\.?\s*\d+|\bTables?\s*\d+)", abs_text):
            findings.append({
                "line": 0,
                "category": "摘要规范",
                "severity": "WARN",
                "match": "cite/fig/table in abstract",
                "message": "摘要中检测到引文序号或图表编号：摘要应自我完整，不放引文号与图表号",
            })
        if re.search(r"\b(?:we|our)\b", abs_text, re.IGNORECASE):
            findings.append({
                "line": 0,
                "category": "摘要规范",
                "severity": "INFO",
                "match": "first person in abstract",
                "message": "摘要中出现第一人称 (we/our)：建议统一使用第三人称（This article / This paper），不混用人称",
            })
        abs_abbrs = set(re.findall(r"\(([A-Z]{2,8})\)", abs_text))
        for ab in sorted(abs_abbrs):
            occ_in_abs = len(re.findall(rf"\b{re.escape(ab)}\b", abs_text))
            if occ_in_abs < 2:
                findings.append({
                    "line": 0,
                    "category": "摘要规范",
                    "severity": "INFO",
                    "match": ab,
                    "message": f"摘要定义了缩写 ({ab}) 但后续在摘要中未再次使用（仅出现 {occ_in_abs} 次）：摘要中仅在出现 ≥2 次时才建议定义缩写",
                })
            if f"({ab})" not in body_text and re.search(rf"\b{re.escape(ab)}\b", body_text):
                findings.append({
                    "line": 0,
                    "category": "缩写独立性",
                    "severity": "WARN",
                    "match": ab,
                    "message": f"摘要定义了缩写 ({ab})，但正文未见重新定义：摘要与正文视为独立模块，正文首次出现须重新定义",
                })

    findings.sort(key=lambda x: (x["line"], x["category"]))
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="课题组英文论文初稿静态规范自检")
    ap.add_argument("input", help="待检查的 .tex / .md / .txt 文件路径")
    ap.add_argument("--output", help="可选：将 JSON 检查结果写入指定文件")
    ap.add_argument("--latex", action="store_true", help="强制开启 LaTeX 规则检查（.tex 自动开启）")
    args = ap.parse_args()

    p = Path(args.input)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
        return 1

    text = p.read_text(encoding="utf-8", errors="ignore")
    is_latex = args.latex or p.suffix.lower() == ".tex" or "\\begin{" in text
    findings = scan_text(text, is_latex)

    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps({"file": str(p), "count": len(findings), "findings": findings}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK: 已写入 {len(findings)} 条检查结果至 {out_p}")
    else:
        if not findings:
            print(f"PASS: 未检测到预设风险 ({p})")
        else:
            print(f"检测到 {len(findings)} 条提示 ({p}):")
            for f in findings:
                loc = f"L{f['line']}" if f["line"] > 0 else "全文"
                print(f"  [{f['severity']}] {loc} ({f['category']}) {f['match']!r} -> {f['message']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
