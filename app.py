import streamlit as st
import os
import pandas as pd
import io
from core.matcher import StudentMatcher
from core.parser import read_word_content
from core.generator import RubricGenerator
from core.grader import GraderAgent
import concurrent.futures #并发库

# --- 页面基础设置 ---
st.set_page_config(page_title="EduFlow 智能批改", page_icon="🎓", layout="wide")

# 初始化 Session State
if 'rubric_generated' not in st.session_state:
    st.session_state.rubric_generated = False
if 'draft_answer' not in st.session_state:
    st.session_state.draft_answer = ""
if 'draft_rubric' not in st.session_state:
    st.session_state.draft_rubric = ""

# 新增：用于保存 成绩单 和 评语单 的 DataFrame
if 'final_df' not in st.session_state:
    st.session_state.final_df = None
if 'details_df' not in st.session_state:
    st.session_state.details_df = None
if 'assignment_name' not in st.session_state:
    st.session_state.assignment_name = "本次作业"


# --- 辅助函数：保存上传的文件 ---
def save_uploaded_file(uploaded_file, save_dir="data/temp_web"):
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


# ==========================================
# UI 布局开始
# ==========================================
st.title("🎓 EduFlow 智能批改与归档系统")
st.markdown("基于 **两阶段大模型流水线** 与 **HITL 人工审计** 的自动化助教平台。")

with st.sidebar:
    st.header("⚙️ 系统配置")
    api_key = st.text_input("🔑 输入大模型 API Key", type="password")
    st.markdown("---")
    st.subheader("📁 基础数据接入")
    roster_file = st.file_uploader("1. 上传极域花名册 (.xlsx)", type=["xlsx"])

col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.header("阶段一：基准生成与审计")
    st.info("💡 操作指引：上传空白考卷，AI 将自动生成标准答案与细则。")
    blank_doc = st.file_uploader("2. 上传空白作业模板 (.docx)", type=["docx"])

    if st.button("🧠 自动生成标准答案与细则", type="primary", use_container_width=True):
        if not api_key or not blank_doc:
            st.warning("⚠️ 请先在侧边栏填写 API Key 并上传空白模板！")
        else:
            with st.spinner("AI 教授正在奋笔疾书，请稍候..."):
                try:
                    doc_path = save_uploaded_file(blank_doc)
                    content = read_word_content(doc_path)
                    generator = RubricGenerator(api_key=api_key)
                    ai_result = generator.generate(content)

                    st.session_state.draft_answer = ai_result.get("standard_answer", "生成失败")
                    st.session_state.draft_rubric = ai_result.get("rubric", "生成失败")
                    st.session_state.rubric_generated = True
                    st.success("✅ 基准生成完毕，请在下方核对！")
                except Exception as e:
                    st.error(f"❌ 生成出错：{e}")

    if st.session_state.rubric_generated:
        st.markdown("### ✍️ 人工审计区 (HITL)")
        audited_answer = st.text_area("标准答案 (可手动修改)", value=st.session_state.draft_answer, height=200)
        audited_rubric = st.text_area("评分细则 (可手动修改)", value=st.session_state.draft_rubric, height=200)

with col2:
    st.header("阶段二：高并发批量批改")
    st.info("💡 操作指引：锁定基准后，上传全班作业，系统将自动批改并汇总。")
    homework_files = st.file_uploader("3. 批量上传学生作业 (.docx)", type=["docx"], accept_multiple_files=True)
    assignment_input = st.text_input("📝 本次作业命名 (新列名)", value="本次作业")

    if st.button("🚀 开始全自动批改", type="primary", use_container_width=True):
        if not st.session_state.rubric_generated:
            st.warning("⚠️ 请先在左侧完成基准生成！")
        elif not roster_file or not homework_files:
            st.warning("⚠️ 请确保已上传花名册和学生作业！")
        else:
            roster_path = save_uploaded_file(roster_file)
            hw_dir = "data/temp_web/hw_batch"
            os.makedirs(hw_dir, exist_ok=True)

            matcher = StudentMatcher(roster_path)
            grader = GraderAgent(api_key=api_key)

            progress_bar = st.progress(0)
            status_text = st.empty()

            score_mapping = {}
            details_log = []  # 👈 新增：用于收集所有人的评语详情
            total_files = len(homework_files)

            # ... 前面的路径创建和实例化代码保持不变 ...

            completed_count = 0


            # ---------------------------------------------------------
            # 🌟 核心升级：定义单个作业的处理管道 (供线程池调用)
            # ---------------------------------------------------------
            def process_single_homework(hw_file):
                try:
                    # 1. 存储文件
                    temp_path = os.path.join(hw_dir, hw_file.name)
                    with open(temp_path, "wb") as f:
                        f.write(hw_file.getbuffer())

                    # 2. 识别身份
                    name, _ = matcher.identify(hw_file.name)
                    if not name:
                        return hw_file.name, None, "匹配失败", None

                    # 3. 提取文本并批改
                    text = read_word_content(temp_path)
                    if not text:
                        return hw_file.name, name, "提取失败", None

                    res = grader.grade(text, audited_answer, audited_rubric)

                    # 4. 打包返回结果
                    detail = {
                        "原文件名": hw_file.name,
                        "姓名": name,
                        "得分": res.get("score", 0),
                        "给学生的评语": res.get("comment", ""),
                        "内部扣分依据": res.get("reason", "")
                    }
                    return hw_file.name, name, "成功", detail
                except Exception as e:
                    return hw_file.name, None, f"异常: {str(e)}", None


            # ---------------------------------------------------------
            # 🚀 核心升级：启用线程池并发执行 (最大并发数设为 10)
            # ---------------------------------------------------------
            MAX_WORKERS = 10

            # 使用 ThreadPoolExecutor 管理并发
            with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                # 提交所有任务到线程池
                future_to_file = {executor.submit(process_single_homework, hw): hw for hw in homework_files}

                # as_completed 允许谁先批改完，就先处理谁的结果 (极大提升 UI 流畅度)
                for future in concurrent.futures.as_completed(future_to_file):
                    completed_count += 1
                    file_info = future_to_file[future]

                    try:
                        # 获取线程执行结果
                        file_name, name, status, detail = future.result()

                        if status == "成功" and detail:
                            score_mapping[name] = detail["得分"]
                            details_log.append(detail)
                        else:
                            st.toast(f"⚠️ {file_name} 处理异常: {status}")

                    except Exception as exc:
                        st.error(f"❌ 严重崩溃 {file_info.name}: {exc}")

                    # 实时刷新进度条和状态文本 (主线程安全)
                    status_text.text(f"⚡ 高并发批改中 ({completed_count}/{total_files}) ... 最新完成: {file_name}")
                    progress_bar.progress(completed_count / total_files)

            # ... 下方的回填成绩和 Session State 保存代码保持不变 ...

            # 回填成绩
            df_roster = matcher.datafile.copy()
            name_col = '姓名' if '姓名' in df_roster.columns else '学生姓名'
            df_roster[assignment_input] = df_roster[name_col].map(score_mapping)
            df_roster[assignment_input] = df_roster[assignment_input].fillna("未交/异常")

            # 存入 Session State 供底部展示
            st.session_state.final_df = df_roster
            st.session_state.details_df = pd.DataFrame(details_log)
            st.session_state.assignment_name = assignment_input

            status_text.text("✅ 批改完成！请在下方核对成绩与评语。")
            st.balloons()

# ==========================================
# 阶段三：全宽布局 - 数据选项卡展示与下载
# ==========================================
if st.session_state.final_df is not None and st.session_state.details_df is not None:
    st.markdown("---")
    st.header("📊 最终结果核对与人工调整")
    st.info("💡 **操作提示**：双击任意单元格即可修改内容。修改完毕后，点击对应选项卡下的按钮进行下载。")

    # 👈 使用 st.tabs 创建极其优雅的选项卡切换
    tab1, tab2 = st.tabs(["📝 主成绩单 (花名册回填)", "💬 AI 评语详情单"])

    with tab1:
        st.subheader("主成绩单")
        edited_roster = st.data_editor(st.session_state.final_df, use_container_width=True, num_rows="dynamic")

        # 成绩单导出流
        roster_buffer = io.BytesIO()
        with pd.ExcelWriter(roster_buffer, engine='openpyxl') as writer:
            edited_roster.to_excel(writer, index=False)

        st.download_button(
            label="📥 下载回填后成绩单 (.xlsx)",
            data=roster_buffer.getvalue(),
            file_name=f"已批改_{st.session_state.assignment_name}_{roster_file.name}",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            key="download_roster"
        )

    with tab2:
        st.subheader("作业评语详情")
        # 让评语表的列宽自适应，方便看大段文字
        edited_details = st.data_editor(st.session_state.details_df, use_container_width=True, num_rows="dynamic")

        # 评语单导出流
        details_buffer = io.BytesIO()
        with pd.ExcelWriter(details_buffer, engine='openpyxl') as writer:
            edited_details.to_excel(writer, index=False)

        st.download_button(
            label="📥 下载独立评语单 (.xlsx)",
            data=details_buffer.getvalue(),
            file_name=f"评语详情_{st.session_state.assignment_name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            key="download_details"
        )