import os
import pandas as pd
from core.matcher import StudentMatcher
from core.parser import read_word_content
from core.grader import GraderAgent


def run_batch_grading(homework_folder, roster_path, api_key, standard_answer, rubric):
    print(f"🚀 [系统启动] 准备对目录 {homework_folder} 进行批量批改...\n" + "=" * 50)

    # 获取文件夹名称，作为成绩单的新列名 (例如："作业14")
    # os.path.normpath 去掉路径末尾多余的斜杠，basename 提取最后一级文件夹名
    assignment_name = os.path.basename(os.path.normpath(homework_folder))
    print(f"📌 本次作业被命名为：【{assignment_name}】 (将作为成绩单新列名)")

    # 1. 引擎初始化
    print("⏳ 正在初始化 AI 引擎与身份识别模块...")
    try:
        matcher = StudentMatcher(roster_path)
        grader = GraderAgent(api_key=api_key)
    except Exception as e:
        print(f"❌ 引擎初始化失败：{e}")
        return

    # 用于存放 【学生姓名 -> 分数】 的映射字典
    score_mapping = {}

    # 用于记录批改详情的列表（供老师审核用）
    details_log = []

    # 2. 遍历文件夹 (忽略隐藏文件)
    files = [f for f in os.listdir(homework_folder) if f.endswith('.docx') and not f.startswith('~$')]

    if not files:
        print("⚠️ 该文件夹下没有找到任何 .docx 后缀的作业！")
        return

    print(f"\n📁 扫描完毕，共发现 {len(files)} 份作业，开始执行流水线批改：\n")

    for index, filename in enumerate(files, 1):
        file_path = os.path.join(homework_folder, filename)
        print(f"[{index}/{len(files)}] 处理 ➔ {filename}")

        # 步骤 A：身份识别
        identified_name, match_score = matcher.identify(filename)
        if not identified_name:
            print(f"   ↳ ⚠️ 识别失败，跳过。")
            continue

        # 步骤 B：文档解析
        student_text = read_word_content(file_path)
        if not student_text:
            print(f"   ↳ ❌ 读取失败，跳过。")
            continue

        # 步骤 C：大模型批改
        print(f"   ↳ AI 正在批改 {identified_name} 的作业...")
        grade_result = grader.grade(student_text, standard_answer, rubric)

        final_score = grade_result.get("score", 0)
        print(f"   ↳ ✅ 完成！得分: {final_score}")

        # 将分数存入字典，例如：{"安凯鑫": 85, "曹月茹": 90}
        score_mapping[identified_name] = final_score

        # 记录详情供参考
        details_log.append({
            "姓名": identified_name,
            "得分": final_score,
            "评语": grade_result.get("comment", "")
        })

    # ==========================================
    # 3. 核心功能：成绩回填与导出 (Data Write-back)
    # ==========================================
    print("\n" + "=" * 50)
    print("🎉 批改结束！正在将成绩回填至花名册...")

    # matcher.datafile 就是我们一开始读取到的、干净的花名册 DataFrame
    df_roster = matcher.datafile.copy()

    # 找到花名册里的姓名列
    name_col = '姓名' if '姓名' in df_roster.columns else '学生姓名'

    # 【最关键的一行代码】使用 map 函数，根据姓名把字典里的分数填入新列
    df_roster[assignment_name] = df_roster[name_col].map(score_mapping)

    # 对于交了作业但在字典里没分数的（比如文件损坏），或者没交作业的，填充为 0 或 "未交"
    # 这里我们填充为 "未交"
    df_roster[assignment_name] = df_roster[assignment_name].fillna("未交")

    # 生成导出的文件名 (在原文件名前面加个"已批改_")
    output_filename = f"已批改_{assignment_name}_{os.path.basename(roster_path)}"

    # 导出最终成绩单
    df_roster.to_excel(output_filename, index=False, engine='openpyxl')

    # 同时把带有“评语”的详情单也导出一份，方便老师针对性辅导
    pd.DataFrame(details_log).to_excel(f"评语详情_{assignment_name}.xlsx", index=False, engine='openpyxl')

    print(f"💾 成绩回填成功！主成绩单已保存至：{output_filename}")
    print(f"📝 附带评语的详情单已保存至：评语详情_{assignment_name}.xlsx")


# --- 本地测试入口 ---
if __name__ == "__main__":
    # 配置参数
    MY_API_KEY = "sk-ce301c31f7cb4f8bbafdf3226b5bd48a"  # ⚠️ 填入你的真实 API KEY

    # 假设你的文件夹名字叫 "作业14"
    FOLDER_PATH = "../data/14"
    ROSTER_FILE = "../data/24工业互联网与大数据应用G5-1班学生成绩登分.xlsx"

    # 标准答案和细则
    STD_ANS = "1. def; 2. lambda; 3. 递归函数; 4. 位置参数; 5. 默认参数..."
    RUBRIC = "理论题严格按标准答案批改，填空题每题4分，判断题每题10分..."

    run_batch_grading(FOLDER_PATH, ROSTER_FILE, MY_API_KEY, STD_ANS, RUBRIC)