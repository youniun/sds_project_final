import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analysis import ROOT, SIZES, load_data, metrics, validate, regional_data
from atlas import region_map

st.set_page_config(page_title="교통사고 현황", layout="wide")
base, BLUE, RUST, INK, GRID = 'light', "#356C89", "#B45332", "#202B35", "#DFE4E3"
REPORT = "https://www.molit.go.kr/USR/policyData/dtl.jsp?id=4852"
TAAS = "https://taas.koroad.or.kr/sta/acs/gus/selectTfcacdOccrrncSttusAnnual.do?menuId=WEB_KMP_OVT_MVT_TAC_TOA"
REGIONS = "https://mods.go.kr/boardDownload.es?bid=12310&list_no=443090&seq=1"
BOUNDARY = "https://github.com/KnellBalm/kr-admin-geojson"
LABEL = {"accidents": "사고 건수", "deaths": "사망자 수", "injuries": "부상자 수",
         "fatality": "100건당 사망자", "injury_rate": "100건당 부상자",
         "acc_share": "사고 비중", "death_share": "사망자 비중", "injury_share": "부상자 비중"}
UNIT = dict(zip(LABEL, ["건", "명", "명", "명", "명", "%", "%", "%"]))
st.html("""<style>
.stMainBlockContainer{max-width:1190px;padding:3.7rem clamp(1rem,4vw,4rem) 3rem}
h1,h2,h3{letter-spacing:-.045em}h1{font-size:2.05rem!important}h2{font-size:1.48rem!important}
h3{font-size:1.12rem!important}[data-testid=stMetricValue]{font-size:clamp(1.2rem,2.4vw,1.9rem);font-variant-numeric:tabular-nums}
[data-testid=stMetric]{border-top:1px solid #a7b5b8;padding-top:.5rem}
[data-testid=stSidebar]{border-right:1px solid #dce2e2}hr{margin:.7rem 0}
</style>""")


@st.cache_data
def read_inputs():
    raw = load_data()
    validate(raw)
    paths = json.loads((ROOT / "data/map_paths.json").read_text("utf-8"))
    if set(paths) != set(raw.loc[raw.dimension == "시도", "category"]):
        raise ValueError("지도와 지역 통계의 시도명이 일치하지 않습니다.")
    return raw, paths, *regional_data(raw)


def plot(fig, key, height=320, x=None, y=None):
    fig.update_layout(template="none", height=height, margin=dict(l=8, r=15, t=26, b=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Malgun Gothic, Noto Sans CJK KR, sans-serif", color=INK),
                      xaxis_title=x, yaxis_title=y, separators=".,",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02))
    fig.update_xaxes(automargin=True, gridcolor=GRID, zeroline=False)
    fig.update_yaxes(automargin=True, gridcolor=GRID, zeroline=False)
    if y == "사고 (건)":
        fig.update_yaxes(tickformat=",d")
    st.plotly_chart(fig, key=key, width="stretch", theme=None,
                    config={"displayModeBar": False, "responsive": True})


def number(key, value):
    return f"{value:,.{0 if key in ['accidents','deaths','injuries'] else 2}f}{UNIT[key]}"


def totals(d, rate="fatality"):
    a, b, c = d[["accidents", "deaths", "injuries"]].sum()
    for col, key, val in zip(st.columns(4), ["accidents", "deaths", "injuries", rate], [a, b, c, 100*(b if rate=="fatality" else c)/a]):
        col.metric(LABEL[key], number(key, val))


def column(d, key, chronological=False, benchmark=None):
    color = BLUE if key == "accidents" else RUST
    if len(d)>14:
        fig = go.Figure(go.Bar(x=d[key], y=d.category, orientation="h", marker_color=color,
                               hovertemplate="%{y}<br>%{x:,.2f}"+UNIT[key]+"<extra></extra>"))
        fig.update_yaxes(autorange="reversed",type="category",dtick=1)
        fig.update_xaxes(rangemode="tozero", title_text=LABEL[key]+" ("+UNIT[key]+")")
        if benchmark is not None:
            fig.add_vline(x=benchmark, line_dash="dot", line_color="#71818A")
        return fig
    values = dict(x=d.category, y=d[key], hovertemplate="%{x}<br>%{y:,.2f}"+UNIT[key]+"<extra></extra>")
    if chronological and key != "accidents":
        fig = go.Figure(go.Scatter(**values, mode="lines+markers", line_color=color))
    else:
        fig = go.Figure(go.Bar(**values, marker_color=color))
    fig.update_xaxes(type="category", showgrid=False, tickangle=-45 if len(d)>7 else 0)
    fig.update_yaxes(rangemode="tozero")
    if benchmark is not None:
        fig.add_hline(y=benchmark, line_dash="dot", line_color="#71818A")
    return fig


def table(d, dim, scope):
    values = d[["category", *LABEL]].rename(columns={"category": dim, **LABEL})
    st.dataframe(values.round(3), hide_index=True, width="stretch")
    st.download_button("선택 데이터 CSV", values.assign(분석범위=scope).to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"교통사고_{scope}_{dim}.csv", mime="text/csv")


def geography(regions, history, districts, paths):
    st.caption("2025년 경찰 접수 인적 피해 사고 · 지도에서 시도를 선택하면 아래 분석이 해당 지역으로 바뀝니다.")
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        key = st.selectbox("지도 색상 지표", list(LABEL)[:5], format_func=LABEL.get)
        state = st.session_state.get("geography", {})
        current = state.get("region", "전국")
        payload = dict(regions=regions[["category", *list(LABEL)[:5]]].to_dict("records"),
                       paths=paths, metric=key, label=LABEL[key], unit=UNIT[key],
                       digits=2 if key in ["fatality","injury_rate"] else 0, selected=current)
        selection = region_map(key="geography", data=payload, default={"region":"전국"},
                               on_region_change=lambda: None)
        name = selection.region or "전국"
    if name not in set(regions.category) | {"전국"}:
        name = "전국"
    trend = history[history.category == name].sort_values("year").copy()
    trend["fatality"] = 100 * trend.deaths / trend.accidents
    prior, latest = trend.iloc[-2], trend.iloc[-1]
    injuries = regions.injuries.sum() if name=="전국" else regions.loc[regions.category==name,"injuries"].item()
    with right:
        st.header(f"{name} 교통사고")
        a, b, c = st.columns(3)
        a.metric("사고 건수", number("accidents",latest.accidents), f"{int(latest.accidents-prior.accidents):+,}건",delta_color="off")
        b.metric("사망자 수", number("deaths",latest.deaths), f"{int(latest.deaths-prior.deaths):+,}명" if latest.deaths!=prior.deaths else "변동 없음",delta_color="off",delta_arrow="auto" if latest.deaths!=prior.deaths else "off")
        c.metric("부상자 수", number("injuries", injuries))
        st.caption("2025년 합계 · 증감은 2024년 대비")
        trend_metric = st.radio("연도별 변화", ["accidents","deaths","fatality"], format_func=LABEL.get, horizontal=True)
        values = trend[trend_metric]
        fig = go.Figure(go.Scatter(x=trend.year.astype(str)+"년",y=values,mode="lines+markers+text",
                        text=[number(trend_metric,v) for v in values],textposition="top center",
                        cliponaxis=False, line=dict(color=BLUE if trend_metric=="accidents" else RUST,width=2)))
        fig.update_yaxes(range=[0,values.max()*1.28])
        fig.update_xaxes(type="category",showgrid=False)
        plot(fig,"regional_trend",200,y=LABEL[trend_metric]+" ("+UNIT[trend_metric]+")")
        national_rate=100*regions.deaths.sum()/regions.accidents.sum()
        if name!="전국":
            local = districts[districts.region == name]
            most = local.loc[local.accidents.idxmax()]
            st.write(f"{name}에서 사고가 가장 많이 집계된 곳은 {most.district}로, "
                     f"{most.accidents:,}건({name} 전체의 {100*most.accidents/latest.accidents:.1f}%)이었다. "
                     f"사고 100건당 사망자는 {name} {latest.fatality:.2f}명, 전국 {national_rate:.2f}명이었다.")
        else:
            first=regions.loc[regions.accidents.idxmax()]
            high=regions.loc[regions.fatality.idxmax()]
            st.write(f"사고 건수는 {first.category}가 {first.accidents:,}건으로 가장 많았고, "
                     f"100건당 사망자는 {high.category}에서 {high.fatality:.2f}명으로 가장 많았다.")
        st.caption("교통량과 주행거리 자료가 없어 운행 한 번당 위험은 비교할 수 없습니다.")
    return name


def explore(raw, regions, districts, name):
    if name == "전국":
        st.header("전국 통계 비교")
        options = ["2025년 시도", *SIZES]
        dim = st.selectbox("비교 기준", options, format_func=lambda k: {"연도별":"2015–2025년 연도별", "2025년 시도":"2025년 시도별"}.get(k, f"2024년 {k}"))
        base = regions if dim=="2025년 시도" else raw.loc[raw.dimension==dim].sort_values("order")
    else:
        st.header(f"{name} 시군구 비교")
        dim = "시군구"
        local = districts.loc[districts.region==name].rename(columns={"district":"category"})
        base = local.assign(order=range(len(local)))
    labels = base.category.tolist()
    with st.expander("비교 항목 및 정렬"):
        if dim == "연도별":
            start, end = st.select_slider("연도 범위", labels, (labels[0], labels[-1]))
            selected = labels[labels.index(start):labels.index(end)+1]
        else:
            selected = st.multiselect("비교 항목", labels, default=labels, key=f"items_{name}_{dim}")
        threshold = st.selectbox("최소 사고 건수", [0,100,500,1000,5000], format_func=lambda n: f"{n:,}건 이상" if n else "제한 없음")
        measure = st.radio("피해 지표", ["사망자", "부상자"], horizontal=True)
        order = st.selectbox("차트 정렬", ["기본 순서", "사고 건수순", "피해 지표순"])
    d = metrics(base[base.category.isin(selected) & (base.accidents >= threshold)])
    if d.empty:
        st.info("표시할 항목이 없습니다. 비교 항목을 추가하거나 최소 사고 건수를 낮춰 주세요.")
        return
    rate, outcome, share = ("fatality","deaths","death_share") if measure=="사망자" else ("injury_rate","injuries","injury_share")
    scope = f"{d.category.iloc[0]}–{d.category.iloc[-1]}" if dim=="연도별" and len(d)>1 else (d.category.iloc[0] if dim=="연도별" else ("2025년" if dim in ["시군구","2025년 시도"] else "2024년"))
    st.caption(f"{scope} · {name} · {dim.replace('2025년 ','')} · {len(d)}개 선택 / 전체 {len(base)}개 · 최소 사고 {threshold:,}건")
    if len(d) != len(base) or dim not in ["시군구","2025년 시도"]:
        totals(d, rate)
    if order != "기본 순서":
        d = d.sort_values("accidents" if order=="사고 건수순" else rate, ascending=False, kind="stable")
    benchmark = 100*base[outcome].sum()/base.accidents.sum()
    left, right = st.columns(2)
    with left:
        st.subheader("사고 발생 건수")
        plot(column(d,"accidents"), "counts", height=max(320,len(d)*21+60), x="사고 (건)" if len(d)>14 else None, y=None if len(d)>14 else "사고 (건)")
    with right:
        st.subheader(f"사고 100건당 {measure}")
        chron = order=="기본 순서" and dim in ["시간대","월별","연도별"] and len(d)==len(base)
        unit = f"{measure} (명 / 100건)"
        plot(column(d,rate,chron,benchmark), "severity", height=max(320,len(d)*21+60), x=unit if len(d)>14 else None, y=None if len(d)>14 else unit)
        st.caption(f"점선은 전체 {len(base)}개 항목의 합계 기준 {benchmark:.2f}명 · 선택 범위 {100*d[outcome].sum()/d.accidents.sum():.2f}명")
    left, right = st.columns(2)
    with left:
        st.subheader("선택 범위의 결론")
        most = d.loc[d.accidents.idxmax()]
        high = d.loc[d[rate].idxmax()]
        st.write(f"사고 건수 최댓값은 {most.category}의 {most.accidents:,}건이다. "
                 f"100건당 {measure} 최댓값은 {high.category}의 {high[rate]:.2f}명이다. "
                 f"이 항목의 사고는 {high.accidents:,}건이고 {measure}는 {high[outcome]:,}명이다.")
    with right:
        st.subheader("데이터의 한계")
        caveat = {"월별":"월마다 일수가 다르며 건수는 일수로 보정하지 않았다. ",
                  "연도별":"연간 집계 사이의 상관에는 장기 추세가 반영될 수 있다. ",
                  "사고 유형":"철길건널목은 전국에서 2건이어서 100건당 비율의 변동성이 크다. "}.get(dim,"")
        st.write(caveat+"집계 항목의 비교이므로 개인의 사망 확률이나 운행당 위험은 알 수 없다.")
    st.divider()
    st.header("두 지표의 관계")
    available = [k for k in LABEL if d[k].notna().all()]
    cx, cy, cs = st.columns([2,2,1])
    x = cx.selectbox("X축", available, format_func=LABEL.get)
    options = [k for k in available if k!=x]
    y = cy.selectbox("Y축", options, index=options.index(rate) if rate in options else 0, format_func=LABEL.get)
    scale = cs.radio("X축 눈금", ["선형", "로그"] if (d[x]>0).all() else ["선형"], horizontal=True)
    fig = go.Figure(go.Scatter(x=d[x], y=d[y], customdata=d.category, mode="markers",
                    marker=dict(size=11,color=BLUE,opacity=.8), hovertemplate="%{customdata}<br>"+LABEL[x]+" %{x:,.2f}"+UNIT[x]+"<br>"+LABEL[y]+" %{y:,.2f}"+UNIT[y]+"<extra></extra>"))
    fig.update_xaxes(type="log" if scale=="로그" else "linear")
    plot(fig,"scatter",330,x=f"{LABEL[x]} ({UNIT[x]})",y=f"{LABEL[y]} ({UNIT[y]})")
    if len(d)>2 and d[x].nunique()>1 and d[y].nunique()>1:
        r = d[x].corr(d[y])
        sign = "양" if r>0 else "음"
        st.caption(f"피어슨 r = {r:.3f} · {len(d)}개 항목의 원래 값 기준. " +
                   (f"두 지표는 {sign}의 선형 상관을 보인다. " if r else "선형 상관이 없다. ") + "상관만으로 원인을 판단할 수 없다.")
    else:
        st.caption("상관계수는 3개 이상 항목에서 두 지표가 모두 변할 때 표시합니다.")
    st.header("발생 규모와 피해의 분포")
    tab1, tab2, tab3 = st.tabs(["구성비", "순위 차이", "수치와 CSV"])
    with tab1:
        fig = go.Figure()
        for field, color in [("acc_share",BLUE),(share,RUST)]:
            fig.add_bar(x=d.category,y=d[field],name=LABEL[field],marker_color=color)
        plot(fig,"shares",y="선택 범위 내 비중 (%)")
        if d[outcome].sum()==0:
            st.caption("선택한 피해 인원이 0명이어서 피해 구성비를 계산할 수 없습니다.")
    with tab2:
        ranks = d.assign(count_rank=d.accidents.rank(ascending=False,method="min"),
                         rate_rank=d[rate].rank(ascending=False,method="min")).sort_values("count_rank",ascending=False)
        fig = go.Figure()
        for row in ranks.itertuples():
            fig.add_scatter(x=[row.count_rank,row.rate_rank],y=[row.category]*2,mode="lines",line_color=GRID,showlegend=False,hoverinfo="skip")
        for field, name, color, symbol in [("count_rank","사고 건수",BLUE,"circle"),("rate_rank",LABEL[rate],RUST,"diamond-open")]:
            fig.add_scatter(x=ranks[field],y=ranks.category,mode="markers",name=name,marker=dict(size=12,color=color,symbol=symbol))
        fig.update_xaxes(dtick=1,range=[.5,len(d)+.5])
        plot(fig,"ranks",max(235,27*len(d)+90),x="선택 항목 내 순위 (공동 순위 허용)")
    with tab3:
        table(d,dim, f"{name}_{scope}")


def sources():
    st.write("지도의 기준 연도는 2025년이다. 시도별 추이는 2023~2025년, 전국 시간대·월·유형 등 세부 분류는 2024년 자료다.")
    st.markdown(f"""| 범위 | 자료 | 집계 단위 |
|---|---|---|
| 2015–2024년 | [국토교통부, 2025년 교통안전 연차보고서]({REPORT}) 표 1-1-2 | 전국 연간 합계 |
| 2025년 | [한국도로교통공단 TAAS]({TAAS}) | 전국 연간 합계 |
| 2024년 | 같은 연차보고서 표 2-2-7·8·9·12·13 | 사고 유형, 도로 종류, 제1당사자 차종, 월, 시간대 |
| 2024년 17개 시도 | [한국의 사회동향 2025]({REGIONS}) 표 Ⅷ-5, TAAS | 사고 발생 지역 |
| 2025년 시도·시군구 | [한국도로교통공단 TAAS 시군구별 교통사고](https://taas.koroad.or.kr/sta/acs/gus/selectSignguTfcacd.do?menuId=WEB_KMP_OVT_TAG_SGT) | 사고 발생지 기준 시군구별 합계 |
| 2023년 시도 | [국토교통부, 2026년도 국가교통안전시행계획](https://itskorea.kr/downloadFile.do?fileId=FILE_000000000107465&fileSn=0) 표 Ⅰ-17 | 사고 건수와 사망자 수 |
| 시도 경계 | [국가공간정보포털 원자료 가공본]({BOUNDARY}) | 2023년 7월 배포 경계를 화면용으로 단순화 |""")
    st.write("경찰이 접수·처리한 인적 피해 도로교통사고를 집계했다. 사망자에는 사고 발생 후 30일 이내 사망한 사람이 포함된다. 차종은 제1당사자 기준이다.")
    st.subheader("분모를 읽는 법")
    st.write("사고 100건당 피해 인원은 피해 인원 합계를 사고 건수 합계로 나누고 100을 곱한다. 한 사고에 여러 명이 다칠 수 있어 100건당 부상자가 100명을 넘을 수 있다. 구성비와 순위는 현재 선택한 항목 안에서 계산한다.")
    st.write("연도별 표는 매년의 전국 합계다. 2024년의 각 세부 표는 같은 사고를 다른 기준으로 나누므로 표끼리 더하거나 서로 교차할 수 없다. 월별 건수에는 달력 일수 차이가 반영된다.")


try:
    raw, paths, regions, districts, history = read_inputs()
except (OSError, ValueError, KeyError) as err:
    st.error(f"자료를 읽을 수 없습니다. data 폴더와 지도 파일을 확인해 주세요. {err}")
    st.stop()

st.title("교통사고 현황")
name = geography(regions, history, districts, paths)
st.divider()
explore(raw, regions, districts, name)
with st.expander("자료 출처와 집계 기준"):
    sources()
