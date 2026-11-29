"""民声先知 · 词元引擎 —— Streamlit 界面（工作台 + 值班处置台）。

侧边栏切换两个页面，共用同一个持久化 Store（data/state.json），
所以工作台生成的工单，值班处置台能立刻看到并处理。

运行：
    pip install streamlit
    streamlit run streamlit_app.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402
from app import comms, demo_cases  # noqa: E402
from app.pipeline import Pipeline  # noqa: E402
from app.store import Store  # noqa: E402

st.set_page_config(page_title="民声先知 · 词元引擎", page_icon="🏛️", layout="wide")

LV = {
    1: ("#b91c1c", "一级响应 · 转 120/110/119 + 属地"),
    2: ("#ea580c", "二级响应 · 转 宣传部/网信办/政法"),
    3: ("#ca8a04", "三级响应 · 派发责任部门工单"),
    4: ("#2563eb", "四级响应 · 自动答复闭环"),
}
STATUS_ZH = {"done": "完成", "warn": "需注意", "critical": "高危", "watching": "追踪中"}
SOURCES = ["12345 热线", "微信", "微博", "抖音", "社区网格", "现场"]


# ---------------------------------------------------------------- 外观：对齐 GovOS 设计系统
def _inject_style() -> None:
    st.markdown(
        """
        <style>
        html, body {
          font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
          background: #060d1a !important;
        }
        [data-testid="stAppViewContainer"] {
          background:
            radial-gradient(1200px 640px at 6% -14%, #0e2a4a 0%, rgba(14,42,74,0) 60%),
            radial-gradient(900px 520px at 106% -6%, #07233f 0%, rgba(7,35,63,0) 55%),
            linear-gradient(180deg, #071224 0%, #050b16 100%) !important;
        }
        [data-testid="stHeader"] { background: transparent !important; }
        [data-testid="stSidebar"] { background: #08111f !important; border-right: 1px solid #17324f; }
        .block-container { padding-top: 1rem; max-width: 1340px; }

        /* 文字：强制提亮（只作用于 Streamlit 原生段落，不影响自定义彩色块） */
        [data-testid="stAppViewContainer"] p,
        [data-testid="stAppViewContainer"] li {
          color: #e6eefb !important; font-size: 15.5px !important; line-height: 1.8 !important;
        }
        [data-testid="stAppViewContainer"] strong { color: #ffffff !important; }
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4,
        [data-testid="stAppViewContainer"] h5,
        [data-testid="stAppViewContainer"] h6 { color: #f2f7ff !important; }
        [data-testid="stCaptionContainer"] p { color: #8ba3c2 !important; font-size: 13px !important; }

        /* 展开卡片：整块深蓝 + 左侧蓝色竖条 */
        [data-testid="stExpander"] {
          background: #0a1626 !important;
          border: 1px solid #17324f !important;
          border-left: 3px solid #1d4ed8 !important;
          border-radius: 12px !important;
          margin-bottom: 10px !important;
          box-shadow: 0 18px 40px -30px #000;
        }
        [data-testid="stExpander"] > details > summary {
          background: linear-gradient(180deg, #0d1c31, #0a1626) !important;
          border-radius: 10px !important;
          padding: 12px 14px !important;
        }
        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span {
          color: #eaf2fc !important; font-weight: 600 !important;
        }
        [data-testid="stExpander"] > details > div { background: transparent !important; }

        /* 输入控件 */
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stNumberInput"] input {
          background: #08131f !important; color: #eaf2fc !important;
          border: 1px solid #1c3a5c !important; border-radius: 9px !important;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {
          background: #08131f !important; border: 1px solid #1c3a5c !important;
          color: #eaf2fc !important; border-radius: 9px !important;
        }
        [data-baseweb="popover"] [role="listbox"] { background: #0b1626 !important; }
        [data-baseweb="popover"] [role="option"] { color: #eaf2fc !important; }

        /* 按钮 */
        [data-testid="stBaseButton-primary"] {
          background: linear-gradient(180deg, #38bdf8, #0284c7) !important;
          border: none !important; color: #041420 !important;
          font-weight: 800 !important; border-radius: 9px !important;
        }
        [data-testid="stBaseButton-secondary"] {
          background: #0b1a2c !important; border: 1px solid #1c3a5c !important;
          color: #dbe8f8 !important; border-radius: 9px !important;
        }
        [data-testid="stRadio"] label p { color: #dbe8f8 !important; }

        /* 数据表 / 提示条 */
        [data-testid="stDataFrame"] { border: 1px solid #17324f !important; border-radius: 10px; }
        [data-testid="stAlert"] {
          background: #0a1626 !important; border: 1px solid #17324f !important;
          border-radius: 10px !important;
        }
        [data-testid="stAlert"] p { color: #dbe8f8 !important; }
        hr { border-color: #17324f !important; }
        #MainMenu { visibility: hidden; }
        [data-testid="stToolbar"] { display: none; }
        footer { visibility: hidden; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _brand_bar(store: Store) -> None:
    """顶部品牌条：深空蓝指挥台风格（青蓝高亮，与浅色临床界面区分）。"""
    s = store.stats()
    pending = len(store.pending_tickets())
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:14px;padding:14px 20px;
             background:linear-gradient(135deg,#0b1a2f 0%,#0a1424 55%,#0b2036 100%);
             border:1px solid #17324f;border-radius:14px;
             box-shadow:0 24px 48px -32px #000, inset 0 1px 0 #1b3a5a;margin-bottom:18px">
          <div style="width:40px;height:40px;border-radius:11px;display:grid;place-items:center;
               background:linear-gradient(145deg,#0ea5e9,#1d4ed8);color:#fff;font-weight:900;
               box-shadow:0 0 18px -4px #0ea5e9">G</div>
          <div>
            <div style="font-weight:800;font-size:16px;color:#f2f7ff;letter-spacing:.2px">
              GovOS 诉求分流台</div>
            <div style="font-size:11px;color:#7e96b5;letter-spacing:.4px">
              社会治理诉求分流中枢 · 6 Agent</div>
          </div>
          <div style="margin-left:auto;display:flex;gap:22px;font-size:12px;color:#9db2cc">
            <span><b style="color:#38bdf8;font-size:14px">6/6</b> 在线</span>
            <span><b style="color:#38bdf8;font-size:14px">10</b> 风险规则</span>
            <span><b style="color:{'#fb7185' if pending else '#34d399'};font-size:14px">{pending}</b> 待处理工单</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


_inject_style()


# ---------------------------------------------------------------- 顶部 KPI 仪表盘（大屏读数）
def render_kpi(store: Store) -> None:
    s = store.stats()
    pending = len(store.pending_tickets())
    items = [
        ("在办诉求", s["total"], "#38bdf8"),
        ("一级响应", s["critical"], "#fb7185"),
        ("待处理工单", pending, "#fbbf24"),
        ("智能体在线", "6/6", "#34d399"),
    ]
    cols = st.columns(4)
    for col, (label, val, color) in zip(cols, items):
        with col:
            st.markdown(
                f"""<div style="background:linear-gradient(180deg,#0b1a2f,#091422);
                     border:1px solid #17324f;border-radius:12px;padding:12px 16px;
                     box-shadow:inset 0 1px 0 #1b3a5a, 0 14px 30px -26px #000">
                  <div style="font-size:11px;color:#7e96b5;letter-spacing:.5px">{label}</div>
                  <div style="font-size:27px;font-weight:800;color:{color};line-height:1.15;
                       font-family:ui-monospace,Consolas,monospace">{val}</div>
                </div>""",
                unsafe_allow_html=True,
            )


def _go(page_name: str) -> None:
    """快速跳转：按钮回调里修改页面选择（回调先于重跑执行，不会冲突）。"""
    st.session_state["nav_page"] = page_name


# ---------------------------------------------------------------- 渲染：工作台
def render_verdict(case: dict) -> None:
    lvl = case.get("level") or 3
    color, route = LV.get(lvl, LV[3])
    qc = case.get("qc", {})
    vc = "#f87171" if qc.get("conflict") else "#4ade80"
    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,{color}22,{color}0d);
             border-left:6px solid {color};border-top:1px solid {color}33;border-radius:10px;
             padding:16px 20px;margin-bottom:6px">
          <div style="font-size:30px;font-weight:800;color:{color}">{lvl} 级响应</div>
          <div style="font-size:15px;color:#c9d5e6;margin:4px 0">{route}</div>
          <div style="font-size:13px;color:#8fa2bf">
            诉求人：{case.get('name')}　·　{case.get('location') or '未明确地址'}　·　
            涉及 {case.get('crowd') or 0} 人　·　质控：<b style="color:{vc}">{qc.get('verdict')}</b>
          </div>
          <div style="font-size:13px;color:#a9b8cc;margin-top:4px">诉求原文：{case.get('text')}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def render_agent(a: dict, case: dict) -> None:
    engine = " ⚡大模型" if a.get("engine") == "llm" else ""
    label = f"【{a['no']}】{a['name']} · {STATUS_ZH.get(a['status'], a['status'])}{engine}"
    with st.expander(label, expanded=a["status"] in ("critical", "warn")):
        st.caption(f"{a['role']} · 置信度 {a['confidence']} · {a['elapsed_ms']}ms")
        st.markdown(f"**{a['headline']}**")
        for p in a.get("points", []):
            st.markdown(f"- {p}")
        render_extra(a["key"], a.get("extra", {}), case)


def render_extra(key: str, e: dict, case: dict) -> None:
    if key == "intake" and e.get("translation"):
        st.dataframe(
            [{"市民原话": t["lay"], "标准诉求": t["term"]} for t in e["translation"]],
            hide_index=True,
        )
    elif key == "risk":
        for r in e.get("risks", []):
            tier = "一级" if r["tier"] == 0 else "二级"
            st.markdown(f"##### {r['name']}　`{tier}`　置信度 {r['confidence']}　→ {r['dept']}")
            st.markdown(f"**为什么高危**：{r['risky']}")
            st.markdown(f"**时效**：{r['window']}　·　**处置**：{r['action']}")
            if r.get("hits"):
                st.markdown("命中证据：" + "、".join(r["hits"]))
            if r.get("ask"):
                st.markdown("补问清单：" + "；".join(r["ask"]))
        if e.get("cleared"):
            st.caption(f"已排查 {e['screened']} 类社会风险；未触发：{'、'.join(e['cleared'][:8])} 等")
    elif key == "grade":
        j = e.get("judgment", {})
        for r in j.get("reasons", []):
            st.markdown(f"- **{r['k']}**｜{r['v']}")
        st.info(f"处置通道：{j.get('route', '')}　·　响应时限 {j.get('sla_minutes', 0) or '立即'} 分钟")
    elif key == "qc":
        checks = e.get("qc", {}).get("checks", [])
        for c in checks:
            icon = {"critical": "🔴", "major": "🟠", "minor": "⚪"}.get(c["level"], "⚪")
            st.markdown(f"{icon} **{c['name']}**：{c['detail']}")
        if not checks:
            st.success("交叉核验全部通过。")
    elif key == "comms":
        comms = e.get("comms", {})
        variants = comms.get("variants", [])
        if variants:
            labels = [v["label"] for v in variants]
            pick = st.selectbox("通报语气", range(len(labels)), format_func=lambda i: labels[i],
                                key=f"tone_{case['id']}")
            st.markdown(
                f"<div style='white-space:pre-wrap;background:#0d1626;color:#c9d5e6;"
                f"border:1px solid #1b2740;border-radius:8px;"
                f"padding:12px'>{variants[pick]['text']}</div>", unsafe_allow_html=True)
        if comms.get("taboos"):
            with st.expander("措辞禁忌"):
                for t in comms["taboos"]:
                    st.markdown(f"- {t}")


# ---------------------------------------------------------------- 渲染：值班处置台
def render_workbench(store: Store) -> None:
    left, mid, rail = st.columns([1, 1.55, 0.8])

    with left:
        st.subheader("诉求接入")
        demo_map = {c["key"]: c for c in demo_cases.CASES}
        demo = st.selectbox("载入演示诉求", ["手动输入"] + list(demo_map),
                            format_func=lambda k: demo_map[k]["title"] if k != "手动输入" else "（手动输入）")
        base = demo_map[demo]["payload"] if demo != "手动输入" else {}

        payload = {
            "name": st.text_input("诉求人", value=base.get("name", "王女士"), key=f"name_{demo}"),
            "phone": st.text_input("联系电话", value=base.get("phone", "13800000000"), key=f"phone_{demo}"),
            "source": st.selectbox("来源渠道", SOURCES,
                                   index=SOURCES.index(base.get("source", "12345 热线")), key=f"src_{demo}"),
            "crowd": st.number_input("涉及人数", min_value=0, value=int(base.get("crowd", 1)), key=f"crowd_{demo}"),
            "location": st.text_input("地址（留空自动抓取）", value=base.get("location", ""), key=f"loc_{demo}"),
            "text": st.text_area("诉求内容", value=base.get("text", ""), height=140, key=f"text_{demo}",
                                 placeholder="例：老人发烧喘不上气，氧气用完了，救命"),
        }

        if st.button("接入并跑完 6 个 Agent", type="primary", use_container_width=True):
            if not payload["text"].strip():
                st.error("诉求内容不能为空")
            else:
                with st.spinner("6 个 Agent 研判中…"):
                    st.session_state["case"] = Pipeline(store).intake(payload)
                st.success("研判完成，工单已进入「值班处置台」")

    with mid:
        st.subheader("研判工作流")
        case = st.session_state.get("case")
        if not case:
            st.info("左侧录入诉求后点「接入并跑完 6 个 Agent」，这里会展示流转结果。")
        else:
            render_verdict(case)
            for key in ("intake", "risk", "grade", "qc", "watch", "comms"):
                a = case.get("agents", {}).get(key)
                if a:
                    render_agent(a, case)

    with rail:
        st.markdown("##### 快速跳转")
        st.button("🛡️ 值班处置台", key="jump_duty", use_container_width=True,
                  on_click=_go, args=("值班处置台",))
        st.button("📱 市民视角", key="jump_report", use_container_width=True,
                  on_click=_go, args=("市民视角",))
        st.markdown("")

        st.markdown("##### 值班快报")
        pend = store.pending_tickets()
        st.markdown(f"待处理工单　**{len(pend)}**")
        for t in pend[:4]:
            st.markdown(f"- `{t['priority']}` {t['subject'][:16]}")
        st.markdown("##### 处置通道")
        st.caption("一级 → 120 / 110 / 119 + 属地")
        st.caption("二级 → 宣传部 / 网信办 / 政法")
        st.caption("三级 → 责任部门工单")
        st.caption("四级 → 自动答复闭环")
        st.markdown("##### 最近留痕")
        rows = store.audit[-3:][::-1]
        if not rows:
            st.caption("暂无记录")
        for e in rows:
            st.caption(f"{e['at'][-8:]} · {e['action']}")


def render_duty(store: Store) -> None:
    tickets = store.pending_tickets()
    if not tickets:
        st.success("✅ 当前没有待处理工单。")
        _render_audit(store)
        return

    label_map = {t["id"]: f"{t['priority']} · {t['subject']} — {t['reason'][:32]}" for t in tickets}
    sel_id = st.selectbox("选择工单", [t["id"] for t in tickets],
                          format_func=lambda tid: label_map[tid], key="duty_sel")
    t = next(x for x in tickets if x["id"] == sel_id)
    case = store.get_case(t["case_id"])
    j = case["judgment"] if case else {}
    qc = case["qc"] if case else {}

    overdue = time.time() > t["due_ts"]
    if overdue:
        st.error("⏰ 该工单已超 SLA")

    st.markdown(f"#### {t['priority']} 工单 · {t['subject']}　`{t['location']}`")
    st.markdown(f"**{t['reason']}**")
    st.markdown("诉求：" + (case.get("text") if case else t.get("text", "")))

    with st.expander("Agent 给的证据"):
        for e in t["evidence"]:
            st.markdown(f"- {e}")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**分级裁判 Agent ③**：`{j.get('level', '—')} 级`")
        st.caption(j.get("summary", ""))
    with c2:
        st.markdown(f"**交叉核验 Agent ④**：`{qc.get('final_level', '—')} 级`　{'(冲突)' if qc.get('conflict') else ''}")
        st.caption(qc.get("verdict", ""))

    note = st.text_input("处置备注（进审计日志）", key=f"note_{t['id']}")
    cols = st.columns(6)
    if cols[0].button("同意定级", key=f"a_{t['id']}"):
        _do(store, t, "agree", note)
    if cols[1].button("升级一级", key=f"b_{t['id']}"):
        _do(store, t, "upgrade", note, 1)
    if cols[2].button("升级二级", key=f"c_{t['id']}"):
        _do(store, t, "upgrade", note, 2)
    if cols[3].button("降级", key=f"d_{t['id']}"):
        _do(store, t, "downgrade", note, max(3, (t.get("level") or 4) + 1))
    if cols[4].button("要求补信息", key=f"e_{t['id']}"):
        _do(store, t, "missing", note)
    if cols[5].button("接管该事项", key=f"f_{t['id']}"):
        _do(store, t, "accept", note)

    _render_audit(store)


def _do(store: Store, t: dict, action: str, note: str, level: int | None = None) -> None:
    if action == "downgrade" and not note.strip():
        st.warning("降级必须写理由，否则不允许降级")
        return
    store.ticket_action(t["id"], action, "值班人员", note.strip(), level)
    st.success("已执行，审计已留痕")
    st.rerun()


def _render_audit(store: Store) -> None:
    with st.expander("审计日志"):
        rows = store.audit[-20:][::-1]
        if not rows:
            st.caption("暂无记录")
        for e in rows:
            st.markdown(f"- {e['at']} `{e['action']}` {e['ticket']}　{e['detail'][:60]}")


# ---------------------------------------------------------------- 渲染：市民视角（手机卡片）
def render_report(store: Store) -> None:
    msg = st.session_state.get("report_msg")
    if msg:
        del st.session_state["report_msg"]
        if msg.get("ok"):
            if msg.get("escalated"):
                st.success(msg.get("message", ""))
            else:
                st.info(msg.get("message", ""))
        else:
            st.warning(msg.get("message", ""))

    cases = list(store.cases.values())
    if not cases:
        st.info("还没有诉求，先去「诉求工作台」录一条。")
        return

    label_map = {c["id"]: f"{c['id']} · {c['name']} · {(c.get('text') or '')[:20]}" for c in cases}
    cid = st.selectbox("选择诉求（模拟市民扫码进入）", list(label_map),
                       format_func=lambda i: label_map[i], key="report_case")
    case = store.get_case(cid)
    lvl = case.get("level") or 3
    color, route = LV.get(lvl, LV[3])
    taken = case.get("stage") == "已接管"
    name = case.get("name") or "市民"
    notice = comms.reply(case, lvl)["primary"]
    upd = (case.get("updated_at") or "")[-8:]

    st.markdown(
        f"""
        <div style="max-width:560px">
          <div style="background:linear-gradient(135deg,#1d4ed8,#1e3a8a);border-radius:16px 16px 6px 6px;
               padding:18px 20px;color:#fff">
            <div style="display:flex;justify-content:space-between;font-size:12px;opacity:.85">
              <span>GovOS · 诉求进度</span><span>{'已接管' if taken else '处理中'}</span>
            </div>
            <div style="font-size:23px;font-weight:800;margin-top:12px">{name}，你好</div>
            <div style="font-size:12.5px;opacity:.88;margin-top:5px">
              {'值班人员已接管你的诉求' if taken else '系统正在研判你的诉求，请稍候'}
            </div>
          </div>
          <div style="background:#ffffff;border-radius:14px;padding:16px 18px;margin-top:-4px;
               box-shadow:0 16px 36px -22px rgba(0,0,0,.65);display:flex;gap:16px;align-items:center">
            <div style="width:64px;height:64px;border-radius:50%;border:3px solid {color};
                 display:flex;flex-direction:column;align-items:center;justify-content:center;
                 color:{color};flex:0 0 auto">
              <div style="font-size:22px;font-weight:800;line-height:1">{lvl}</div>
              <div style="font-size:10px;margin-top:1px">级</div>
            </div>
            <div>
              <div style="font-size:15px;font-weight:800;color:#0f172a">
                {'已进入快速响应通道' if lvl <= 2 else '已进入处置流程'}</div>
              <div style="font-size:12px;color:#64748b;margin-top:3px">{route}</div>
              <div style="font-size:11px;color:#94a3b8;margin-top:3px">更新于 {upd}</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### 情况有变化？")
    if st.button("🆘　情况更紧急了　·　病情加重、事态恶化", key=f"w_{cid}", use_container_width=True):
        _report(store, case, "worse", "情况更紧急")
    if st.button("👥　很多人跟帖也说这样　·　我们小区/单位不少人同样遭遇", key=f"s_{cid}", use_container_width=True):
        _report(store, case, "spread", "多人跟帖同诉")
    if st.button("📣　有人开始传谣了　·　出现不实信息、煽动性言论", key=f"r_{cid}", use_container_width=True):
        _report(store, case, "rumor", "出现传谣")
    st.caption("点一下会立刻重新评估，值班人员同时收到提醒——不是普通留言。")

    if taken:
        st.markdown(
            """<div style="max-width:560px;background:#f1f5f9;border-radius:12px;padding:13px 16px;
                 color:#334155;font-size:13px;margin-top:8px">
                 <b>已接管</b>　值班人员已经接管你的诉求，会在办理完成后与你联系。</div>""",
            unsafe_allow_html=True,
        )

    st.markdown(
        f"""<div style="max-width:560px;background:#ffffff;border-radius:12px;padding:15px 17px;
             margin-top:10px;box-shadow:0 14px 30px -24px rgba(0,0,0,.6)">
             <div style="font-size:12px;font-weight:800;color:#2563eb;letter-spacing:.3px">给你的答复</div>
             <div style="font-size:13.5px;color:#334155;line-height:1.8;margin-top:8px">{notice}</div>
           </div>
           <div style="max-width:560px;font-size:11.5px;color:#8ba3c2;line-height:1.7;margin-top:12px">
             温馨提示：处置期间请以官方渠道发布的信息为准，不要转发未经核实的内容；涉及人身安全请直接拨打 110 / 120 / 119。
           </div>""",
        unsafe_allow_html=True,
    )


def _report(store: Store, case: dict, kind: str, label: str) -> None:
    result = Pipeline(store).recheck(case, {"kind": kind, "label": label, "text": label})
    st.session_state["report_msg"] = result
    st.rerun()


# ---------------------------------------------------------------- 入口
store = Store()  # 持久化 Store，与网页版共用 data/state.json

_brand_bar(store)

nav_left, nav_right = st.columns([4, 1])
with nav_left:
    page = st.radio("页面", ["诉求工作台", "值班处置台", "市民视角"],
                    horizontal=True, label_visibility="collapsed", key="nav_page")
with nav_right:
    if st.button("清空全部数据", use_container_width=True):
        store.reset()
        st.rerun()

render_kpi(store)

if page == "诉求工作台":
    render_workbench(store)
elif page == "值班处置台":
    st.subheader("🛡️ 值班处置台")
    render_duty(store)
else:
    st.subheader("📱 市民视角")
    render_report(store)
