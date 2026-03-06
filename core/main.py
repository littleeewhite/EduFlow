import os
import pandas as pd
from core.matcher import StudentMatcher
from core.parser import read_word_content
from core.generator import RubricGenerator
from core.grader import GraderAgent


def run_eduflow_system(blank_homework_path, homework_folder, roster_path, api_key):
    print("🎓 ======================================================= 🎓")
    print("          EduFlow 智能批改系统 (End-to-End 完全体)          ")
    print("🎓 ======================================================= 🎓\n")

    # 引擎初始化
    print("⏳ 正在初始化 AI 引擎池...")
    try:
        matcher = StudentMatcher(roster_path)
        generator = RubricGenerator(api_key=api_key)
        grader = GraderAgent(api_key=api_key)
    except Exception as e:
        print(f"❌ 引擎初始化失败，请检查配置：{e}")
        return

    # ==========================================
    # 阶段 1：解析老师上传的“空白作业”
    # ==========================================
    print(f"\n[阶段 1] 读取空白作业试卷 ➔ {os.path.basename(blank_homework_path)}")
    blank_content = read_word_content(blank_homework_path)

    if not blank_content:
        print("❌ 空白作业读取失败，流水线终止。")
        return
    print(f"✅ 成功提取试题内容，共 {len(blank_content)} 字。")

    # ==========================================
    # 阶段 2：AI 自动做题与生成细则 (Drafting)
    # ==========================================
    print("\n[阶段 2] AI 正在根据试卷生成【标准答案】和【评分细则】...")
    ai_draft = generator.generate(blank_content)

    draft_answer = ai_draft.get("standard_answer", "")
    draft_rubric = ai_draft.get("rubric", "")

    print("-" * 40)
    print("🤖 AI 生成的【标准答案】：\n", draft_answer)
    print("\n🤖 AI 生成的【评分细则】：\n", draft_rubric)
    print("-" * 40)

    # ==========================================
    # 阶段 3：人工审计与锁定 (Human-in-the-Loop)
    # ==========================================
    print("\n[阶段 3] 进入人工审计环节 (HITL)...")
    print("⚠️ 模拟网页端的交互：老师审阅了上述内容，并进行了微调确认。")

    # 在这里，我们将 AI 生成的草稿直接作为最终确认版（实际网页中，这里是用户修改后的文本框内容）
    audited_answer = draft_answer
    audited_rubric = draft_rubric + "\n【人工补充提示】：请严格按照上述标准执行，注意错别字扣分。"
    print("✅ 老师已签署确认，评判基准已锁定！\n")

    # ==========================================
    # 阶段 4：批量批改与花名册回填 (Batch & Write-back)
    # ==========================================
    assignment_name = os.path.basename(os.path.normpath(homework_folder))
    print(f"[阶段 4] 开始批量批改目录 ➔ 【{assignment_name}】")

    score_mapping = {}

    files = [f for f in os.listdir(homework_folder) if f.endswith('.docx') and not f.startswith('~$')]

    for index, filename in enumerate(files, 1):
        file_path = os.path.join(homework_folder, filename)
        print(f"  [{index}/{len(files)}] 正在处理 ➔ {filename}")

        # 1. 认人
        identified_name, _ = matcher.identify(filename)
        if not identified_name:
            print("     ↳ ⚠️ 无法识别身份，跳过。")
            continue

        # 2. 读作业
        student_text = read_word_content(file_path)
        if not student_text:
            print("     ↳ ❌ 文件读取失败，跳过。")
            continue

        # 3. AI 批改 (传入刚才老师确认过的 audited_answer 和 audited_rubric)
        print(f"     ↳ AI 正在思考 {identified_name} 的得分...")
        grade_result = grader.grade(student_text, audited_answer, audited_rubric)

        final_score = grade_result.get("score", 0)
        print(f"     ↳ ✅ {identified_name} 最终得分: {final_score}")

        # 记录分数字典
        score_mapping[identified_name] = final_score

    # 成绩回填逻辑
    df_roster = matcher.datafile.copy()
    name_col = '姓名' if '姓名' in df_roster.columns else '学生姓名'

    # 字典映射写入新列
    df_roster[assignment_name] = df_roster[name_col].map(score_mapping)
    df_roster[assignment_name] = df_roster[assignment_name].fillna("未交/异常")

    output_filename = f"已批改_{assignment_name}_{os.path.basename(roster_path)}"
    df_roster.to_excel(output_filename, index=False, engine='openpyxl')

    print("\n" + "=" * 50)
    print(f"🎉 全部流程执行完毕！")
    print(f"💾 成绩已精准回填，最终花名册保存至：{output_filename}")


if __name__ == "__main__":
    # 配置你的测试路径和密钥
    MY_API_KEY = "sk-ce301c31f7cb4f8bbafdf3226b5bd48a"  # ⚠️ 填入真实 API KEY

    # 1. 老师手里的空白作业试卷
    BLANK_DOC = "../data/作业14.docx"

    # 2. 学生提交上来的作业文件夹
    STUDENT_FOLDER = "../data/作业14"

    # 3. 极域系统下载的班级花名册
    ROSTER_FILE = "../data/24工业互联网与大数据应用G5-1班学生成绩登分.xlsx"

    # 启动完全体系统！
    run_eduflow_system(BLANK_DOC, STUDENT_FOLDER, ROSTER_FILE, MY_API_KEY)