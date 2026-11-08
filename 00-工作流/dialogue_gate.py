# -*- coding: utf-8 -*-
"""项目侧「对话占比」闸门（v-0-0-3-19 主理人裁定：硬门槛 ≥20%）。

背景：第三方 `viral_novel_audit.py` 把对话占比硬编码为 ≥25%（平台默认建议）。
主理人 2026-11-08 裁定：有些剧情不需要对话，强行为了满足数据增加对话反而
降低质量 → 项目验收门槛改为 **≥20%**，其余子项仍以 `viral_audit` 为准。

本脚本**不改第三方脚本、不改设定**，只复刻它的 `QUOTED` / `count_words` /
`dialogue_ratio` 口径，按项目门槛给出可复现的 PASS / FAIL 与退出码。

口径（与 `04-分析与评审/06-正文质检工具口径说明.md` 一致）：
  · QUOTED 只认 " / “” / 『』 / 「」 ，**不认 【】**
  · count_words = 中文字符 + 英文词，**不含数字、标点**
  · 占比 = 引号内有效字 / 全文有效字

用法：
  python 00-工作流/dialogue_gate.py "03-正文/ch0001_没有眼皮.md"
  python 00-工作流/dialogue_gate.py --all "03-正文"
  python 00-工作流/dialogue_gate.py <文件> --threshold 0.20
"""
import argparse
import io
import os
import re
import sys

CJK = re.compile(r"[\u4e00-\u9fff]")
QUOTED = re.compile(r"[\"“”『』「」「」]([^\"“”『』「」]{1,200}?)[\"“”『』「」]")

DEFAULT_THRESHOLD = 0.20


def count_words(text):
    """中文字符 + 英文词数（不含数字、标点）。"""
    return len(CJK.findall(text)) + len(re.findall(r"[A-Za-z]+", text))


def dialogue_stats(path):
    with io.open(path, encoding="utf-8") as f:
        text = f.read()
    total = count_words(text)
    groups = QUOTED.findall(text)
    quoted = sum(count_words(x) for x in groups)
    ratio = quoted / total if total else 0.0
    return total, quoted, len(groups), ratio


def check(path, threshold):
    total, quoted, groups, ratio = dialogue_stats(path)
    ok = ratio >= threshold
    name = os.path.basename(path)
    print("%-28s 全文 %5d 字 ｜ 对白 %4d 字 / %3d 组 ｜ 占比 %5.2f%% ｜ 门槛 %.0f%% ｜ %s"
          % (name, total, quoted, groups, ratio * 100, threshold * 100,
             "PASS" if ok else "FAIL"))
    return ok


def main():
    ap = argparse.ArgumentParser(description="项目侧对话占比闸门（默认 ≥20%）")
    ap.add_argument("path", nargs="?", help="单个 .md 文件")
    ap.add_argument("--all", dest="all_dir", help="批量校验目录下的 ch*.md")
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                    help="门槛，默认 0.20（v-0-0-3-19 主理人裁定）")
    args = ap.parse_args()

    if not args.path and not args.all_dir:
        ap.error("需提供 <path> 或 --all <目录>")

    print("=" * 88)
    print("项目对话占比闸门 ｜ 门槛 ≥%.0f%% ｜ 口径复刻 viral_novel_audit（不认【】，不含数字标点）"
          % (args.threshold * 100))
    print("=" * 88)

    if args.all_dir:
        files = sorted(
            os.path.join(args.all_dir, x) for x in os.listdir(args.all_dir)
            if re.match(r"^ch\d{4}_.*\.md$", x))
        results = [check(p, args.threshold) for p in files]
        print("-" * 88)
        print("合计 %d 章 ｜ 通过 %d ｜ 未通过 %d"
              % (len(results), sum(results), len(results) - sum(results)))
        return 0 if all(results) else 1

    return 0 if check(args.path, args.threshold) else 1


if __name__ == "__main__":
    sys.exit(main())
