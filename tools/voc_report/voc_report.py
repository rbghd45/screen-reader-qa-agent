"""VOC 주간 리포트 자동화

삼성닷컴 NPS 운영에서 매주 손으로 하던 일(VOC 분류 > 결함 의심 건 추리기 > 전주 대비 증감 보고)을
스크립트 하나로 옮긴 것.

python -m tools.voc_report.voc_report --input tools/voc_report/sample_voc.csv --out reports/voc
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

RULES_PATH = Path(__file__).parent / "rules.yaml"


@dataclass
class Rules:
    categories: list[dict]
    defect_signals: list[str]

    @classmethod
    def load(cls, path: Path = RULES_PATH) -> "Rules":
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return cls(data["categories"], [s.lower() for s in data["defect_signals"]])

    def label(self, key: str) -> str:
        return next((c["label"] for c in self.categories if c["key"] == key), "기타")


def classify(text: str, rules: Rules) -> str:
    t = text.lower()
    for cat in rules.categories:
        if any(str(k).lower() in t for k in cat["keywords"]):
            return cat["key"]
    return "other"


def is_defect_suspect(text: str, rules: Rules) -> bool:
    t = text.lower()
    return any(s in t for s in rules.defect_signals)


def build(df: pd.DataFrame, rules: Rules) -> pd.DataFrame:
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["week"] = df["date"].dt.to_period("W-SUN").apply(lambda p: p.start_time.date())
    df["category"] = df["text"].apply(lambda t: classify(t, rules))
    df["defect_suspect"] = df["text"].apply(lambda t: is_defect_suspect(t, rules))
    return df


def weekly_table(df: pd.DataFrame) -> pd.DataFrame:
    return df.pivot_table(index="week", columns="category", values="text", aggfunc="count", fill_value=0)


def render(df: pd.DataFrame, rules: Rules, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    table = weekly_table(df)
    weeks = list(table.index)
    this_week, last_week = weeks[-1], weeks[-2]

    # 1) 추이 차트
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for col in table.columns:
        ax.plot([str(w) for w in weeks], table[col], marker="o", label=col)
    ax.set_title("Weekly VOC by category")
    ax.set_xlabel("Week (Mon)")
    ax.set_ylabel("VOC count")
    ax.grid(alpha=0.3)
    ax.legend(ncol=3, fontsize=8)
    fig.tight_layout()
    chart = out_dir / "voc_trend.png"
    fig.savefig(chart, dpi=120)
    plt.close(fig)

    # 2) 전주 대비 표
    lines = [
        "# VOC 주간 리포트",
        "",
        f"- 기준 주차: {this_week} (전주 {last_week})",
        f"- 이번 주 VOC: {int(table.loc[this_week].sum())}건 / 전주 {int(table.loc[last_week].sum())}건",
        "",
        "![trend](voc_trend.png)",
        "",
        "| 카테고리 | 이번 주 | 전주 | 증감 |",
        "| --- | ---: | ---: | ---: |",
    ]
    changes = []
    for col in table.columns:
        now, prev = int(table.loc[this_week, col]), int(table.loc[last_week, col])
        diff = now - prev
        pct = f"{diff / prev:+.0%}" if prev else "신규"
        if col != "other":
            changes.append((diff, col))
        lines.append(f"| {rules.label(col)} | {now} | {prev} | {diff:+d} ({pct}) |")

    # 3) 결함 의심 건 (재현 확인 대상)
    suspects = df[(df["week"] == this_week) & df["defect_suspect"]]
    top = suspects.groupby(["category", "text"]).size().sort_values(ascending=False).head(5)
    lines += ["", f"## 재현 확인 대상 (결함 의심 {len(suspects)}건 중 상위 5개 문구)", ""]
    lines += ["| 카테고리 | VOC | 건수 |", "| --- | --- | ---: |"]
    lines += [f"| {rules.label(c)} | {t} | {n} |" for (c, t), n in top.items()]

    # 4) 국가별
    by_country = df[df["week"] == this_week]["country"].value_counts().head(5)
    lines += ["", "## 국가별 상위 5", "", "| 국가 | 건수 |", "| --- | ---: |"]
    lines += [f"| {c} | {n} |" for c, n in by_country.items()]

    biggest = max(changes)
    lines += ["", "## 한 줄 요약", "", f"- 가장 크게 늘어난 카테고리: {rules.label(biggest[1])} ({biggest[0]:+d}건)"]

    report = out_dir / "weekly_report.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="VOC 주간 리포트 생성")
    parser.add_argument("--input", default=str(Path(__file__).parent / "sample_voc.csv"))
    parser.add_argument("--out", default="reports/voc")
    args = parser.parse_args()
    rules = Rules.load()
    df = build(pd.read_csv(args.input), rules)
    print(f"saved: {render(df, rules, Path(args.out))}")


if __name__ == "__main__":
    main()
