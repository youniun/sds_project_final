from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
COUNTS = ["accidents", "deaths", "injuries"]
EXPECTED = [196349, 2521, 278482]
SIZES = {"시간대": 12, "월별": 12, "도로 종류": 6, "사고 유형": 4,
         "제1당사자 차종": 12, "연도별": 11, "시도": 17}


def load_data():
    national = pd.read_csv(ROOT / "data/accidents.csv")
    regions = pd.read_csv(ROOT / "data/regions_2024.csv")
    regions = regions.assign(dimension="시도", order=range(len(regions)), source="한국의 사회동향 2025 · 표 Ⅷ-5")
    return pd.concat([national, regions], ignore_index=True)


def validate(df):
    if df.groupby("dimension").size().to_dict() != SIZES:
        raise ValueError("집계 기준 또는 항목 수가 일치하지 않습니다.")
    if df.isna().any().any() or df.duplicated(["dimension", "category"]).any():
        raise ValueError("빈 값 또는 중복 행이 있습니다.")
    if (df[COUNTS] < 0).any().any() or (df[COUNTS] % 1 != 0).any().any() or (df.accidents == 0).any():
        raise ValueError("집계값을 확인해 주세요.")
    for key, group in df.groupby("dimension"):
        if key == "연도별":
            group = group.loc[group.category == "2024년"]
        if group[COUNTS].sum().tolist() != EXPECTED:
            raise ValueError(f"{key} 합계가 2024년 전국 통계와 일치하지 않습니다.")


def metrics(df):
    d = df.sort_values("order").copy()
    d["fatality"] = 100 * d.deaths / d.accidents
    d["injury_rate"] = 100 * d.injuries / d.accidents
    for count, share in zip(COUNTS, ["acc_share", "death_share", "injury_share"]):
        total = d[count].sum()
        d[share] = 100 * d[count] / total if total else float("nan")
    return d


def regional_data(raw):
    """Check published totals before separating districts from their subtotals."""
    districts = pd.read_csv(ROOT / "data/districts_2025.csv")
    previous = pd.read_csv(ROOT / "data/regions_2023.csv").set_index("category")
    if districts.isna().any().any() or districts.duplicated(["region", "district"]).any():
        raise ValueError("시군구 표에 누락 또는 중복이 있습니다.")
    subtotals = districts[districts.district == "합계"].set_index("region")
    details = districts[districts.district != "합계"].copy()
    provinces = subtotals.drop("전국")
    historical = raw[raw.dimension == "시도"].set_index("category")
    for name, data in [("시군구", provinces), ("2023년", previous.drop("전국"))]:
        if set(data.index) != set(historical.index):
            raise ValueError(f"{name} 시도 구성이 일치하지 않습니다.")
    summed = details.groupby("region")[COUNTS].sum().sort_index()
    if not summed.equals(provinces[COUNTS].sort_index()) or details[COUNTS].lt(0).any().any():
        raise ValueError("시군구 집계와 시도 합계가 일치하지 않습니다.")
    annual = raw[raw.dimension == "연도별"].set_index("category")
    for year, frame, cols in [(2023, previous, COUNTS[:2]), (2025, subtotals, COUNTS)]:
        expected = annual.loc[f"{year}년", cols].tolist()
        if frame.loc["전국", cols].tolist() != expected or frame.drop("전국")[cols].sum().tolist() != expected:
            raise ValueError(f"{year}년 지역 합계와 전국 총계가 일치하지 않습니다.")
    series = []
    for year, frame in [(2023,previous),(2024,historical),(2025,subtotals)]:
        counts = frame[COUNTS[:2]].copy()
        if "전국" not in counts.index:
            counts.loc["전국"] = counts.sum()
        series.append(counts.rename_axis("category").reset_index().assign(year=year))
    regions = provinces.loc[historical.index, COUNTS].rename_axis("category").reset_index()
    return metrics(regions.assign(order=range(len(regions)))), details, pd.concat(series,ignore_index=True)
